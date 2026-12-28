"""Knowledge use cases: ingestion, permission-aware search and grounded answers."""

from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

import ollama
from sqlalchemy import select
from sqlalchemy.orm import Session

from enterprise_platform.core.audit import record_audit
from enterprise_platform.core.config import get_settings
from enterprise_platform.core.embeddings import OllamaEmbeddingProvider
from enterprise_platform.domains.knowledge.ingestion.service import (
    calculate_content_hash,
    chunk_text,
    detect_language,
    extract_text,
    generate_chunk_id,
    normalize_text,
)
from enterprise_platform.domains.knowledge.models import (
    KnowledgeACL,
    KnowledgeChunk,
    KnowledgeDocument,
    KnowledgeDocumentVersion,
)
from enterprise_platform.domains.knowledge.prompts import (
    INSUFFICIENT,
    SYSTEM_PROMPT,
    build_rag_prompt,
)
from enterprise_platform.domains.knowledge.retrieval.hybrid import reciprocal_rank_fusion
from enterprise_platform.domains.knowledge.retrieval.lexical import lexical_search
from enterprise_platform.domains.knowledge.retrieval.permissions import readable_by
from enterprise_platform.domains.knowledge.retrieval.vector import vector_search

logger = logging.getLogger(__name__)

EMBEDDING_DIMENSIONS = 1024
BATCH_SIZE = 20


class ModelUnavailable(RuntimeError):
    """Ollama is not reachable or the configured model is not installed."""


def embed_texts(texts: list[str]) -> list[list[float]]:
    settings = get_settings()
    provider = OllamaEmbeddingProvider(
        model=settings.EMBEDDING_MODEL,
        base_url=settings.OLLAMA_BASE_URL,
        max_retries=1,
        batch_size=BATCH_SIZE,
    )
    try:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), BATCH_SIZE):
            vectors.extend(provider.embed(texts[start : start + BATCH_SIZE]))
    except RuntimeError as exc:
        raise ModelUnavailable("Embedding model unavailable") from exc
    if any(len(v) != EMBEDDING_DIMENSIONS for v in vectors):
        raise ModelUnavailable(f"Embedding model must produce {EMBEDDING_DIMENSIONS} dimensions")
    return vectors


def generate_answer(prompt: str) -> str:
    settings = get_settings()
    try:
        client = ollama.Client(host=settings.OLLAMA_BASE_URL, timeout=120)
        response = client.chat(
            model=settings.CHAT_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
        return response.message.content or INSUFFICIENT
    except Exception as exc:
        logger.warning("Chat model call failed: %s", type(exc).__name__)
        raise ModelUnavailable("Chat model unavailable") from exc


def ingest_document(
    db: Session, user: dict[str, Any], filename: str, content: bytes, mime_type: str
) -> tuple[KnowledgeDocument, bool]:
    """Store, chunk and embed a validated file. Returns (document, duplicate)."""
    sha256 = hashlib.sha256(content).hexdigest()
    document = db.scalars(
        select(KnowledgeDocument).where(
            KnowledgeDocument.tenant_id == user["tenant_id"],
            KnowledgeDocument.owner_user_id == user["user_id"],
            KnowledgeDocument.sha256 == sha256,
        )
    ).first()
    if document and document.processing_status == "COMPLETED":
        return document, True
    if document is None:
        document = KnowledgeDocument(
            document_id=str(uuid.uuid4()),
            tenant_id=user["tenant_id"],
            owner_user_id=user["user_id"],
            created_by=user["user_id"],
            name=filename,
            original_filename=filename,
            mime_type=mime_type,
            sha256=sha256,
            file_size=len(content),
            storage_key=f"knowledge/{user['tenant_id']}/{user['user_id']}/{sha256}",
            access_scope="PRIVATE",
        )
        db.add(document)
    document.processing_status = "PROCESSING"
    db.commit()

    model = get_settings().EMBEDDING_MODEL
    try:
        chunks = chunk_text(normalize_text(extract_text(filename, content)))
        vectors = embed_texts([c["text"] for c in chunks])
        version = KnowledgeDocumentVersion(
            document_id=document.id,
            version_number=1,
            processing_status="COMPLETED",
            embedding_model=model,
            model_digest=model[:64],
            chunk_count=len(chunks),
        )
        db.add(version)
        db.flush()
        for chunk, vector in zip(chunks, vectors, strict=True):
            db.add(
                KnowledgeChunk(
                    chunk_id=generate_chunk_id(
                        document.document_id, version.id, chunk["chunk_index"]
                    ),
                    tenant_id=document.tenant_id,
                    document_id=document.id,
                    document_version_id=version.id,
                    chunk_index=chunk["chunk_index"],
                    section_heading=chunk["section_heading"],
                    extracted_content=chunk["text"],
                    content_hash=calculate_content_hash(chunk["text"]),
                    vector_embedding=vector,
                    language=detect_language(chunk["text"]),
                )
            )
        document.processing_status = "COMPLETED"
        record_audit(
            db, user, "knowledge.document.ingested",
            resource_type="knowledge_document", resource_id=document.id,
        )
        db.commit()
    except (ValueError, ModelUnavailable):
        db.rollback()
        document.processing_status = "FAILED"
        db.commit()
        raise
    return document, False


def list_documents(db: Session, user: dict[str, Any], skip: int, limit: int) -> list:
    stmt = select(KnowledgeDocument).where(readable_by(user))
    return list(db.scalars(stmt.order_by(KnowledgeDocument.id.desc()).offset(skip).limit(limit)))


def get_readable(db: Session, document_id: str, user: dict[str, Any]) -> KnowledgeDocument | None:
    return db.scalars(
        select(KnowledgeDocument).where(
            KnowledgeDocument.document_id == document_id, readable_by(user)
        )
    ).first()


def get_manageable(
    db: Session, document_id: str, user: dict[str, Any]
) -> KnowledgeDocument | None:
    """Only the owner or a tenant admin may see or change grants."""
    document = db.scalars(
        select(KnowledgeDocument).where(
            KnowledgeDocument.document_id == document_id,
            KnowledgeDocument.tenant_id == user["tenant_id"],
        )
    ).first()
    if document and (document.owner_user_id == user["user_id"] or "admin" in user["roles"]):
        return document
    return None


def active_grants(db: Session, document: KnowledgeDocument) -> list[KnowledgeACL]:
    stmt = select(KnowledgeACL).where(
        KnowledgeACL.document_id == document.id, KnowledgeACL.revoked_at.is_(None)
    )
    return list(db.scalars(stmt))


def set_read_access(
    db: Session, user: dict[str, Any], document: KnowledgeDocument, user_id: int, allow: bool
) -> None:
    grants = [g for g in active_grants(db, document) if g.user_id == user_id]
    if allow and not grants:
        db.add(KnowledgeACL(document_id=document.id, user_id=user_id, permission="READ"))
    if not allow:
        for grant in grants:
            grant.revoked_at = datetime.now(UTC)
    record_audit(
        db, user, "knowledge.access.granted" if allow else "knowledge.access.revoked",
        resource_type="knowledge_document", resource_id=document.id,
        details={"user_id": user_id},
    )
    db.commit()


def search(
    db: Session, user: dict[str, Any], query: str, mode: str, limit: int
) -> list[dict[str, Any]]:
    candidates = limit * 4
    lexical = lexical_search(db, query, user, candidates) if mode != "vector" else []
    vector = (
        vector_search(db, embed_texts([query])[0], user, candidates) if mode != "lexical" else []
    )
    return [
        {
            "chunk_id": chunk.chunk_id,
            "document_id": document.document_id,
            "document_title": document.name,
            "section": chunk.section_heading,
            "page": chunk.page_number,
            "text": chunk.extracted_content,
            "score": score,
        }
        for chunk, document, score in reciprocal_rank_fusion(lexical, vector, limit=limit)
    ]


def answer(
    db: Session, user: dict[str, Any], query: str, mode: str, limit: int
) -> dict[str, Any]:
    hits = search(db, user, query, mode, limit)
    if not hits:
        return {"answer": INSUFFICIENT, "grounded": False, "citations": []}
    text = generate_answer(build_rag_prompt(query, [h["text"] for h in hits]))
    citations = [
        {"index": i, **{k: h[k] for k in ("document_id", "document_title", "section", "chunk_id")}}
        for i, h in enumerate(hits, 1)
    ]
    grounded = INSUFFICIENT not in text
    return {"answer": text, "grounded": grounded, "citations": citations if grounded else []}

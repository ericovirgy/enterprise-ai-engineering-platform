from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session
from starlette import status

from enterprise_platform.core.auth import get_current_user
from enterprise_platform.database import async_session_factory
from enterprise_platform.domains.knowledge.models import (
    KnowledgeACL,
    KnowledgeDocument,
)

router = APIRouter(prefix="/v1/knowledge", tags=["knowledge"])


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    tenant_id: int = Query(default=1, ge=1),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(async_session_factory),
):
    """Upload and ingest a document."""
    import hashlib

    import magic

    content = await file.read()
    
    # Validate file
    from enterprise_platform.domains.knowledge.ingestion.service import validate_file
    mime = magic.from_buffer(content[:2048], mime=True)
    is_valid, error = validate_file(file.filename or "unknown", content, mime)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )
    
    # Calculate SHA-256
    sha256 = hashlib.sha256(content).hexdigest()
    
    # Check for duplicate
    existing = db.query(KnowledgeDocument).filter(
        KnowledgeDocument.sha256 == sha256,
        KnowledgeDocument.tenant_id == tenant_id,
    ).first()
    if existing:
        return {"document_id": existing.document_id, "duplicate": True}
    
    # Save document
    storage_key = f"knowledge/{tenant_id}/{sha256[:12]}_{file.filename}"
    
    # Create document record
    import uuid
    doc = KnowledgeDocument(
        document_id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        owner_user_id=current_user.get("user_id", 1),
        name=file.filename or "unknown",
        original_filename=file.filename or "unknown",
        mime_type=mime,
        sha256=sha256,
        file_size=len(content),
        storage_key=storage_key,
        classification="INTERNAL",
        access_scope="TENANT",
        language="en",
        processing_status="PENDING",
        created_by=current_user.get("user_id", 1),
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    
    # Start background processing
    background_tasks.add_task(
        process_document_task,
        document_id=doc.document_id,
        content=content,
        mime_type=mime,
        tenant_id=tenant_id,
        user_id=current_user.get("user_id", 1),
        db=db,
    )
    
    return {"document_id": doc.document_id}


@router.get("/documents")
async def list_documents(
    local_kw: str = Query(default="", description="Local keyword filter"),
    tenant_id: int = Query(default=1, ge=1, description="Tenant ID"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(async_session_factory),
):
    """List documents in a tenant."""
    from enterprise_platform.domains.knowledge.models import KnowledgeDocument
    
    query = db.query(KnowledgeDocument).filter(KnowledgeDocument.tenant_id == tenant_id)

    # ACL filtering: only show documents user has access to
    # User with owner role can see all documents in their tenant
    user_id = current_user.get("user_id", 1)
    user_role = current_user.get("role", "viewer")
    
    if user_role != "owner":
        query = query.filter(
            KnowledgeDocument.owner_user_id == user_id,
        )
    
    documents = await db.run_sync(lambda: query.all())
    
    return [
        {
            "id": doc.id,
            "document_id": doc.document_id,
            "tenant_id": doc.tenant_id,
            "owner_user_id": doc.owner_user_id,
            "name": doc.name,
            "original_filename": doc.original_filename,
            "mime_type": doc.mime_type,
            "sha256": doc.sha256,
            "file_size": doc.file_size,
            "storage_key": doc.storage_key,
            "classification": doc.classification,
            "access_scope": doc.access_scope,
            "language": doc.language,
            "processing_status": doc.processing_status,
            "active_version": doc.active_version,
            "created_by": doc.created_by,
            "created_at": doc.created_at.isoformat() if doc.created_at else None,
            "updated_at": doc.updated_at.isoformat() if doc.updated_at else None,
        }
        for doc in documents
    ]


@router.get("/documents/{document_id}")
async def get_document(
    document_id: str,
    tenant_id: int = Query(default=1, ge=1),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(async_session_factory),
):
    """Get document details."""
    from enterprise_platform.domains.knowledge.models import KnowledgeDocument
    
    doc = await db.get(KnowledgeDocument, document_id)
    # Also filter by tenant_id
    if not doc or doc.tenant_id != tenant_id:
        return {"detail": "Document not found"}
    
    # ACL check: user can access if they are the owner or have explicit ACL grant
    user_id = current_user.get("user_id", 1)
    user_role = current_user.get("role", "viewer")
    
    if user_role != "owner" and doc.owner_user_id != user_id:
        # Check for explicit ACL grant
        from enterprise_platform.domains.knowledge.models import KnowledgeACL
        acl = await db.get(KnowledgeACL, {"document_id": doc.id, "user_id": user_id, "permission": "READ"})
        if not acl:
            return {"detail": "Access denied"}
    
    return {
        "id": doc.id,
        "document_id": doc.document_id,
        "tenant_id": doc.tenant_id,
        "owner_user_id": doc.owner_user_id,
        "name": doc.name,
        "original_filename": doc.original_filename,
        "mime_type": doc.mime_type,
        "sha256": doc.sha256,
        "file_size": doc.file_size,
        "storage_key": doc.storage_key,
        "classification": doc.classification,
        "access_scope": doc.access_scope,
        "language": doc.language,
        "processing_status": doc.processing_status,
        "active_version": doc.active_version,
        "created_by": doc.created_by,
        "created_at": doc.created_at.isoformat() if doc.created_at else None,
        "updated_at": doc.updated_at.isoformat() if doc.updated_at else None,
    }


@router.post("/documents/{document_id}/reprocess")
async def reprocess_document(
    document_id: str,
    tenant_id: int = Query(default=1, ge=1),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(async_session_factory),
):
    """Reprocess a document for embedding and chunking."""
    from enterprise_platform.domains.knowledge.models import KnowledgeDocument
    
    doc = await db.get(KnowledgeDocument, document_id)
    if not doc or doc.tenant_id != tenant_id:
        return {"detail": "Document not found"}
    
    # ACL check
    user_id = current_user.get("user_id", 1)
    user_role = current_user.get("role", "viewer")
    
    if user_role != "owner" and doc.owner_user_id != user_id:
        from enterprise_platform.domains.knowledge.models import KnowledgeACL
        acl = await db.get(KnowledgeACL, {"document_id": doc.id, "user_id": user_id, "permission": "READ"})
        if not acl:
            return {"detail": "Access denied"}
    
    # Start reprocessing in background
    background_task = process_document_task(
        document_id=doc.document_id,
        content="",  # Would need to reload content
        mime_type=doc.mime_type,
        tenant_id=tenant_id,
        user_id=user_id,
        db=db,
    )
    
    return {"message": "Document reprocessing started", "document_id": doc.document_id}


@router.get("/documents/{document_id}/access")
async def get_document_access(
    document_id: str,
    tenant_id: int = Query(default=1, ge=1),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(async_session_factory),
):
    """Get ACL entries for a document."""
    
    acl_entries = await db.execute(select(KnowledgeACL).filter(KnowledgeACL.document_id == document_id))
    acl_entries = acl_entries.scalars().all()
    
    return [
        {
            "id": entry.id,
            "document_id": entry.document_id,
            "user_id": entry.user_id,
            "role": entry.role,
            "permission": entry.permission,
            "granted_at": entry.granted_at.isoformat() if entry.granted_at else None,
            "revoked_at": entry.revoked_at.isoformat() if entry.revoked_at else None,
        }
        for entry in acl_entries
    ]


@router.put("/documents/{document_id}/access")
async def manage_document_access(
    document_id: str,
    permission: str,
    user_id: int = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(async_session_factory),
):
    """Modify ACL entries for a document."""
    from sqlalchemy import func, select

    from enterprise_platform.domains.knowledge.models import KnowledgeDocument
    
    doc = await db.get(KnowledgeDocument, document_id)
    if not doc or doc.tenant_id != tenant_id:
        return {"detail": "Document not found"}
    
    # Owner can manage ACLs
    user_id_current = current_user.get("user_id", 1)
    user_role = current_user.get("role", "viewer")
    
    if user_role != "owner" and doc.owner_user_id != user_id_current:
        return {"detail": "Only document owner can manage ACLs"}
    
    # If user_id not provided, use current user
    if user_id is None:
        user_id = user_id_current
    
    # Check if ACL entry exists
    result = await db.execute(
        select(KnowledgeACL).filter(
            KnowledgeACL.document_id == doc.id,
            KnowledgeACL.user_id == user_id,
        )
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        existing.permission = permission
        existing.granted_at = func.now()
    else:
        new_entry = KnowledgeACL(
            document_id=doc.id,
            user_id=user_id,
            permission=permission,
        )
        db.add(new_entry)
    
    await db.commit()

    # Persist audit event for ACL modification
    import asyncio

    from enterprise_platform.domains.knowledge.service import _add_audit_event
    asyncio.create_task(
        _add_audit_event(
            db=db,
            action="acl_modification",
            tenant_id=tenant_id,
            user_id=user_id_current,
            resource_type="acl",
            resource_id=document_id,
            details={"user_id": user_id, "permission": permission},
        )
    )

    return {"message": f"ACL updated: user {user_id} has {permission} permission on document {document_id}"}


@router.post("/search", status_code=status.HTTP_200_OK)
async def search_knowledge(
    query: str,
    tenant_id: int = Query(default=1, ge=1),
    user_id: int = 1,
    top_k: int = 10,
    retrieval_strategy: str = "hybrid",
    db: Session = Depends(async_session_factory),
):
    """Execute authorized knowledge retrieval."""
    from enterprise_platform.domains.knowledge.retrieval.hybrid import HybridRetriever
    from enterprise_platform.domains.knowledge.retrieval.lexical import LexicalRetriever
    from enterprise_platform.domains.knowledge.retrieval.vector import VectorRetriever
    
    if retrieval_strategy == "lexical":
        retriever = LexicalRetriever(db)
    elif retrieval_strategy == "vector":
        retriever = VectorRetriever(db)
    else:
        retriever = HybridRetriever(db)
    
    # Search is async for vector/lexical retrieval
    results = await retriever.search(query, tenant_id, user_id, top_k)
    
    formatted = []
    for chunk, score, rank_data in results:
        formatted.append({
            "chunk_id": chunk.chunk_id,
            "document_id": chunk.document_id,
            "content": chunk.extracted_content[:500] + ("..." if len(chunk.extracted_content) > 500 else ""),
            "section": chunk.section_heading,
            "page": chunk.page_number,
            "lexical_rank": rank_data.get("lexical_rank"),
            "vector_rank": rank_data.get("vector_rank"),
            "combined_rank": rank_data.get("combined_rank"),
            "content_hash": chunk.content_hash,
            "language": chunk.language,
        })
    
    return {
        "query": query,
        "strategy": retrieval_strategy,
        "results": formatted,
        "result_count": len(formatted),
        "tenant_id": tenant_id,
        "user_id": user_id,
    }


@router.post("/query", status_code=status.HTTP_200_OK)
async def knowledge_query(
    request: dict,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(async_session_factory),
):
    """Execute retrieval and grounded answer generation."""
    from enterprise_platform.domains.knowledge.service import KnowledgeService
    
    service = KnowledgeService(db)
    return service.answer(
        query=request.get("query", ""),
        tenant_id=current_user.get("tenant_id", 1),
        user_id=current_user.get("user_id", 1),
        top_k=request.get("top_k", 5),
    )


def process_document_task(document_id, content, mime_type, tenant_id, user_id, db):
    """Background task for document processing."""
    import asyncio

    from enterprise_platform.domains.knowledge.ingestion.service import IngestionPipeline
    
    pipeline = IngestionPipeline(db)
    result = asyncio.run(pipeline.process(
        document_id=document_id,
        tenant_id=tenant_id,
        owner_user_id=user_id,
        filename="document",
        content=content,
        mime_type=mime_type,
    ))
    
    return result


def process_document_version_task(document_id, version_id):
    """Background task for document version processing."""
    import asyncio

    from enterprise_platform.domains.knowledge.ingestion.service import IngestionPipeline
    
    pipeline = IngestionPipeline(db)
    result = asyncio.run(pipeline.process_version(
        document_id=document_id,
        version_id=version_id,
    ))
    
    return result

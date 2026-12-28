from __future__ import annotations

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.sql import func

from enterprise_platform.database import Base


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String(36), unique=True, nullable=False, index=True)
    tenant_id = Column(Integer, nullable=False, index=True)
    owner_user_id = Column(Integer, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    mime_type = Column(String(100), nullable=False)
    sha256 = Column(String(64), nullable=False, unique=True, index=True)
    file_size = Column(Integer, nullable=False)
    storage_key = Column(String(255), nullable=False, unique=True, index=True)
    classification = Column(String(32), nullable=False, server_default="INTERNAL")
    access_scope = Column(String(16), nullable=False, server_default="TENANT")
    language = Column(String(16), nullable=False, server_default="en")
    processing_status = Column(String(32), nullable=False, server_default="PENDING")
    active_version = Column(Integer, nullable=False, server_default="1")
    created_by = Column(Integer, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        Index("ix_knowledge_documents_tenant", "tenant_id"),
        Index("ix_knowledge_documents_sha256", "sha256"),
        Index("ix_knowledge_documents_active", "active_version"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "document_id": self.document_id,
            "tenant_id": self.tenant_id,
            "owner_user_id": self.owner_user_id,
            "name": self.name,
            "original_filename": self.original_filename,
            "mime_type": self.mime_type,
            "sha256": self.sha256,
            "file_size": self.file_size,
            "storage_key": self.storage_key,
            "classification": self.classification,
            "access_scope": self.access_scope,
            "language": self.language,
            "processing_status": self.processing_status,
            "active_version": self.active_version,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class KnowledgeDocumentVersion(Base):
    __tablename__ = "knowledge_document_versions"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    processing_status = Column(String(32), nullable=False, server_default="PENDING")
    extraction_configuration = Column(JSON, nullable=True)
    chunking_configuration = Column(JSON, nullable=True)
    embedding_provider = Column(String(64), nullable=False, server_default="ollama")
    embedding_model = Column(String(64), nullable=False, server_default="bge-m3")
    embedding_dimensions = Column(Integer, nullable=False, server_default="1024")
    model_digest = Column(String(64), nullable=False)
    extraction_started_at = Column(DateTime(timezone=True), nullable=True)
    extraction_completed_at = Column(DateTime(timezone=True), nullable=True)
    processing_completed_at = Column(DateTime(timezone=True), nullable=True)
    error_details = Column(Text, nullable=True)
    chunk_count = Column(Integer, nullable=False, server_default="0")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), nullable_onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_knowledge_doc_versions_document", "document_id"),
        Index("ix_knowledge_doc_versions_embedding_model", "embedding_model"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "document_id": self.document_id,
            "version_number": self.version_number,
            "processing_status": self.processing_status,
            "embedding_provider": self.embedding_provider,
            "embedding_model": self.embedding_model,
            "embedding_dimensions": self.embedding_dimensions,
            "model_digest": self.model_digest,
            "chunk_count": self.chunk_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True)
    chunk_id = Column(String(36), unique=True, nullable=False, index=True)
    tenant_id = Column(Integer, nullable=False, index=True)
    document_id = Column(Integer, nullable=False, index=True)
    document_version_id = Column(
        Integer, nullable=False, index=True
    )
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, nullable=True)
    section_heading = Column(String(255), nullable=True)
    extracted_content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False, index=True)
    vector_embedding = Column(Vector(1024), nullable=False)
    lexical_search_representation = Column(Text, nullable=True)
    language = Column(String(16), nullable=False, server_default="en")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_knowledge_chunks_document", "document_id"),
        Index("ix_knowledge_chunks_tenant", "tenant_id"),
        Index("ix_knowledge_chunks_content_hash", "content_hash"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "chunk_id": self.chunk_id,
            "tenant_id": self.tenant_id,
            "document_id": self.document_id,
            "document_version_id": self.document_version_id,
            "chunk_index": self.chunk_index,
            "page_number": self.page_number,
            "section_heading": self.section_heading,
            "content_hash": self.content_hash,
            "vector_embedding": self.vector_embedding.json() if hasattr(self.vector_embedding, 'json') else str(self.vector_embedding),
            "lexical_search_representation": self.lexical_search_representation,
            "language": self.language,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class KnowledgeACL(Base):
    __tablename__ = "knowledge_acl"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, nullable=False, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    role = Column(String(32), nullable=True)
    permission = Column(String(16), nullable=False)  # READ, WRITE, ADMIN
    granted_at = Column(DateTime(timezone=True), server_default=func.now())
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_knowledge_acl_document", "document_id"),
        Index("ix_knowledge_acl_user", "user_id"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "document_id": self.document_id,
            "user_id": self.user_id,
            "role": self.role,
            "permission": self.permission,
            "granted_at": self.granted_at.isoformat() if self.granted_at else None,
            "revoked_at": self.revoked_at.isoformat() if self.revoked_at else None,
        }
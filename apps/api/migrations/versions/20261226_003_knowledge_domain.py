"""Knowledge domain: documents, chunks, embeddings, and ACL.

Revision ID: 20261226_003
Revises: 20261226_002
Create Date: 2026-12-26 11:07:00.000000
"""

import sqlalchemy as sa
from alembic import op
import json

# revision identifiers, used by Alembic.
revision = "20261226_003"
down_revision = "20261226_002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Run upgrades: create knowledge tables."""

    # Create knowledge_documents table
    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.String(36), unique=True, nullable=False, index=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False, index=True),
        sa.Column("owner_user_id", sa.Integer(), nullable=False, index=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False, index=True),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(255), nullable=False, unique=True, index=True),
        sa.Column("classification", sa.String(32), nullable=False, server_default="INTERNAL"),
        sa.Column("access_scope", sa.String(16), nullable=False, server_default="TENANT"),
        sa.Column("language", sa.String(16), nullable=False, server_default="en"),
        sa.Column("processing_status", sa.String(32), nullable=False, server_default="PENDING"),
        sa.Column("active_version", sa.Integer(), nullable=False, server_default=1),
        sa.Column("created_by", sa.Integer(), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable_onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_knowledge_documents_tenant", "knowledge_documents", ["tenant_id"])
    op.create_index("ix_knowledge_documents_sha256", "knowledge_documents", ["sha256"])
    op.create_index("ix_knowledge_documents_active", "knowledge_documents", ["active_version"])

    # Create knowledge_document_versions table
    op.create_table(
        "knowledge_document_versions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False, index=True),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("processing_status", sa.String(32), nullable=False, server_default="PENDING"),
        sa.Column("extraction_configuration", sa.JSON(), nullable=True),
        sa.Column("chunking_configuration", sa.JSON(), nullable=True),
        sa.Column("embedding_provider", sa.String(64), nullable=False, server_default="ollama"),
        sa.Column("embedding_model", sa.String(64), nullable=False, server_default="bge-m3"),
        sa.Column("embedding_dimensions", sa.Integer(), nullable=False, server_default=1024),
        sa.Column("model_digest", sa.String(64), nullable=False),
        sa.Column("extraction_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("extraction_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processing_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_details", sa.Text(), nullable=True),
        sa.Column("chunk_count", sa.Integer(), nullable=False, server_default=0),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable_onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(["document_id"], ["knowledge_documents.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_knowledge_doc_versions_document", "knowledge_document_versions", ["document_id"])
    op.create_index("ix_knowledge_doc_versions_embedding_model", "knowledge_document_versions", ["embedding_model"])

    # Create knowledge_chunks table
    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("chunk_id", sa.String(36), unique=True, nullable=False, index=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False, index=True),
        sa.Column("document_id", sa.Integer(), nullable=False, index=True),
        sa.Column("document_version_id", sa.Integer(), nullable=False, index=True),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("section_heading", sa.String(255), nullable=True),
        sa.Column("extracted_content", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False, index=True),
        sa.Column("vector_embedding", sa.JSON(), nullable=False),
        sa.Column("lexical_search_representation", sa.TEXT(), nullable=True),
        sa.Column("language", sa.String(16), nullable=False, server_default="en"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(
            ["document_id"], ["knowledge_documents.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["document_version_id"],
            ["knowledge_document_versions.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_knowledge_chunks_document", "knowledge_chunks", ["document_id"])
    op.create_index("ix_knowledge_chunks_tenant", "knowledge_chunks", ["tenant_id"])
    op.create_index("ix_knowledge_chunks_content_hash", "knowledge_chunks", ["content_hash"])

    # Create knowledge_acl table
    op.create_table(
        "knowledge_acl",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False, index=True),
        sa.Column("user_id", sa.Integer(), nullable=True, index=True),
        sa.Column("role", sa.String(32), nullable=True),
        sa.Column("permission", sa.String(16), nullable=False),  # READ, WRITE, ADMIN
        sa.Column("granted_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["document_id"], ["knowledge_documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_knowledge_acl_document", "knowledge_acl", ["document_id"])
    op.create_index("ix_knowledge_acl_user", "knowledge_acl", ["user_id"])


def downgrade() -> None:
    """Run downgrades: drop knowledge tables (reverse order)."""

    op.drop_index("ix_knowledge_acl_user", "knowledge_acl", if_exists=True)
    op.drop_index("ix_knowledge_acl_document", "knowledge_acl", if_exists=True)
    op.drop_table("knowledge_acl")
    op.drop_index("ix_knowledge_chunks_content_hash", "knowledge_chunks", if_exists=True)
    op.drop_index("ix_knowledge_chunks_tenant", "knowledge_chunks", if_exists=True)
    op.drop_index("ix_knowledge_chunks_document", "knowledge_chunks", if_exists=True)
    op.drop_table("knowledge_chunks")
    op.drop_index("ix_knowledge_doc_versions_embedding_model", "knowledge_document_versions", if_exists=True)
    op.drop_index("ix_knowledge_doc_versions_document", "knowledge_document_versions", if_exists=True)
    op.drop_table("knowledge_document_versions")
    op.drop_index("ix_knowledge_documents_active", "knowledge_documents", if_exists=True)
    op.drop_index("ix_knowledge_documents_sha256", "knowledge_documents", if_exists=True)
    op.drop_index("ix_knowledge_documents_tenant", "knowledge_documents", if_exists=True)
    op.drop_table("knowledge_documents")
"""Permission-aware retrieval filtering for Knowledge domain.

Ensures that only authorized documents are returned in search results.
Filters are applied at the SQL level, before candidate retrieval.
"""

from sqlalchemy import or_

from enterprise_platform.domains.knowledge.models import KnowledgeACL, KnowledgeDocument


def build_permission_filter(user_id: int, tenant_id: int):
    """Build a SQLAlchemy filter for document access control.
    
    Returns a filter that ensures:
    - User owns the document (owner_user_id == user_id)
    - OR user has explicit READ grant (not revoked)
    - AND document belongs to user's tenant
    
    This filter is applied at the SQL level, never in Python post-filtering.
    """
    return or_(
        # Owner access
        KnowledgeDocument.owner_user_id == user_id,
        # Explicit ACL grant
        KnowledgeACL.id.is_not(None),
    ) & (KnowledgeDocument.tenant_id == tenant_id)


def check_document_access(
    document_id: int,
    user_id: int,
    tenant_id: int,
    db,
) -> bool:
    """Check if a user has access to a specific document.
    
    Returns True if user has READ access to the document.
    """
    from enterprise_platform.domains.knowledge.models import KnowledgeACL, KnowledgeDocument
    
    doc = db.query(KnowledgeDocument).filter(
        KnowledgeDocument.id == document_id,
        KnowledgeDocument.tenant_id == tenant_id,
    ).first()
    
    if not doc:
        return False
    
    # Owner always has access
    if doc.owner_user_id == user_id:
        return True
    
    # Check explicit ACL
    acl = db.query(KnowledgeACL).filter(
        KnowledgeACL.document_id == document_id,
        KnowledgeACL.user_id == user_id,
        KnowledgeACL.permission == "READ",
        KnowledgeACL.revoked_at.is_(None),
    ).first()
    
    return acl is not None


def revoke_access(document_id: int, user_id: int, db) -> bool:
    """Revoke a user's access to a document.
    
    Returns True if revocation was successful.
    """
    from sqlalchemy import func

    from enterprise_platform.domains.knowledge.models import KnowledgeACL
    
    acl = db.query(KnowledgeACL).filter(
        KnowledgeACL.document_id == document_id,
        KnowledgeACL.user_id == user_id,
        KnowledgeACL.revoked_at.is_(None),
    ).first()
    
    if acl:
        acl.revoked_at = func.now()
        db.commit()
        return True
    return False
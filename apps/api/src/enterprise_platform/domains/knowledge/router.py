"""Knowledge API. Tenant and user come from the authenticated principal."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from enterprise_platform.core.auth import get_current_user, require_role
from enterprise_platform.database import get_db
from enterprise_platform.domains.knowledge import service
from enterprise_platform.domains.knowledge.ingestion.service import MAX_FILE_SIZE, validate_file

router = APIRouter(prefix="/v1/knowledge", tags=["knowledge"])


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    mode: Literal["hybrid", "lexical", "vector"] = "hybrid"
    limit: int = Field(5, ge=1, le=20)


class AccessRequest(BaseModel):
    user_id: int = Field(ge=1)
    allow: bool = True


def _manageable(db: Session, document_id: str, user: dict):
    document = service.get_manageable(db, document_id, user)
    if document is None:
        raise HTTPException(404, "Document not found")
    return document


@router.post("/documents", status_code=201)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("operator")),
) -> dict[str, Any]:
    content = file.file.read(MAX_FILE_SIZE + 1)
    filename = (file.filename or "unnamed").replace("\\", "/").rsplit("/", 1)[-1][:255]
    valid, error = validate_file(filename, content)
    if not valid:
        raise HTTPException(400, error)
    try:
        document, duplicate = service.ingest_document(
            db, user, filename, content, (file.content_type or "application/octet-stream")[:100]
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    except service.ModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from None
    return {**document.to_dict(), "duplicate": duplicate}


@router.get("/documents")
def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    return {"documents": [d.to_dict() for d in service.list_documents(db, user, skip, limit)]}


@router.get("/documents/{document_id}")
def get_document(
    document_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    document = service.get_readable(db, document_id, user)
    if document is None:
        raise HTTPException(404, "Document not found")
    return document.to_dict()


@router.get("/documents/{document_id}/access")
def get_document_access(
    document_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    document = _manageable(db, document_id, user)
    return {"grants": [g.to_dict() for g in service.active_grants(db, document)]}


@router.put("/documents/{document_id}/access")
def manage_document_access(
    document_id: str,
    body: AccessRequest,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("operator")),
) -> dict[str, Any]:
    document = _manageable(db, document_id, user)
    service.set_read_access(db, user, document, body.user_id, body.allow)
    return {"document_id": document_id, "user_id": body.user_id, "read_access": body.allow}


@router.post("/search")
def search_knowledge(
    body: SearchRequest, db: Session = Depends(get_db), user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    try:
        return {"results": service.search(db, user, body.query, body.mode, body.limit)}
    except service.ModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from None


@router.post("/query")
def knowledge_query(
    body: SearchRequest, db: Session = Depends(get_db), user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    try:
        return service.answer(db, user, body.query, body.mode, body.limit)
    except service.ModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from None

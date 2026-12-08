from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.schemas import DocumentResponse, DocumentUploadResponse
from app.database.db import get_db
from app.services.documents import DocumentService


router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=list[DocumentResponse])
def get_documents(
    document_id: int | None = None,
    name: str | None = None,
    author: str | None = None,
    publication_year: int | None = None,
    source: str | None = None,
    words: list[str] | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[DocumentResponse]:
    documents = DocumentService(db).get(
        document_id=document_id,
        name=name,
        author=author,
        publication_year=publication_year,
        source=source,
        words=words,
    )
    return [DocumentResponse.model_validate(document, from_attributes=True) for document in documents]


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> DocumentUploadResponse:
    if not file.filename or not file.filename.lower().endswith(".txt"):
        raise HTTPException(status_code=400, detail="Only .txt files are supported")

    try:
        document = await DocumentService(db).upload_document(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return DocumentUploadResponse(
        document_id=document.document_id,
        name=document.name,
        file_name=document.file_name,
    )

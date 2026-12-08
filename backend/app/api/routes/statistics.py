from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas import DocumentStatisticsResponse, WordFrequencyResponse
from app.database.db import get_db
from app.services.statistics import StatisticsService


router = APIRouter(prefix="/statistics", tags=["statistics"])


@router.get("/documents/{document_id}", response_model=DocumentStatisticsResponse)
def get_document_statistics(document_id: int, db: Session = Depends(get_db)) -> DocumentStatisticsResponse:
    try:
        return StatisticsService(db).get_document_statistics(document_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/word-frequencies", response_model=list[WordFrequencyResponse])
def get_word_frequencies(
    document_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[WordFrequencyResponse]:
    return StatisticsService(db).get_word_frequencies(document_id)

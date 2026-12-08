from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.schemas import (
    WordContextResponse,
    WordIndexResponse,
    WordLocationResponse,
    WordOccurrenceResponse,
    WordResponse,
)
from app.database.db import get_db
from app.services.words import WordService


router = APIRouter(prefix="/words", tags=["words"])


@router.get("", response_model=list[WordResponse])
def get_words(
    document_ids: list[int] | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[WordResponse]:
    words = WordService(db).get(document_ids=document_ids)
    return [WordResponse.model_validate(word, from_attributes=True) for word in words]


@router.get("/occurrences", response_model=list[WordOccurrenceResponse])
def get_occurrences(
    words: list[str] = Query(...),
    db: Session = Depends(get_db),
) -> list[WordOccurrenceResponse]:
    rows = WordService(db).get_occurrences(words)
    return [WordOccurrenceResponse(**row) for row in rows]


@router.get("/by-location", response_model=WordLocationResponse)
def get_word_by_location(
    location_type: str,
    document_id: int | None = None,
    line_number: int | None = None,
    position_in_line: int | None = None,
    recipe_id: int | None = None,
    sentence_number: int | None = None,
    position_in_sentence: int | None = None,
    db: Session = Depends(get_db),
) -> WordLocationResponse:
    try:
        row = WordService(db).get_by_location(
            location_type=location_type,
            document_id=document_id,
            line_number=line_number,
            position_in_line=position_in_line,
            recipe_id=recipe_id,
            sentence_number=sentence_number,
            position_in_sentence=position_in_sentence,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not row:
        raise HTTPException(status_code=404, detail="No word found at this location")

    return WordLocationResponse(**row)


@router.get("/occurrences/{occurrence_id}/context", response_model=WordContextResponse)
def get_context(
    occurrence_id: int,
    lines: int = Query(2, ge=0, le=20),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    try:
        return WordService(db).get_context(occurrence_id, lines)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/index", response_model=list[WordIndexResponse])
def get_index(
    word_ids: list[int] | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    return WordService(db).index(word_ids=word_ids)

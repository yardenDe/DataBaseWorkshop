from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.schemas import ExpressionCreate, ExpressionOccurrenceResponse, ExpressionResponse
from app.database.db import get_db
from app.services.expressions import ExpressionService


router = APIRouter(prefix="/expressions", tags=["expressions"])


@router.get("", response_model=list[ExpressionResponse])
def get_expressions(db: Session = Depends(get_db)) -> list[ExpressionResponse]:
    expressions = ExpressionService(db).get_all()
    return [
        ExpressionResponse.model_validate(expression, from_attributes=True)
        for expression in expressions
    ]


@router.post("", response_model=ExpressionResponse)
def create_expression(payload: ExpressionCreate, db: Session = Depends(get_db)) -> ExpressionResponse:
    try:
        expression = ExpressionService(db).create(payload.name)
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))

    return ExpressionResponse.model_validate(expression, from_attributes=True)


@router.get("/search", response_model=list[ExpressionOccurrenceResponse])
def search_expression_occurrences(
    words: list[str] = Query(...),
    db: Session = Depends(get_db),
) -> list[ExpressionOccurrenceResponse]:
    """Find occurrences of an expression without saving it."""
    return ExpressionService(db).search_occurrences(words)


@router.get("/{expression_id}/occurrences", response_model=list[ExpressionOccurrenceResponse])
def get_expression_occurrences(
    expression_id: int,
    db: Session = Depends(get_db),
) -> list[ExpressionOccurrenceResponse]:
    """Find occurrences of a previously saved expression by its ID."""
    try:
        return ExpressionService(db).get_occurrences(expression_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

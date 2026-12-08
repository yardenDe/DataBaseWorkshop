from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas import (
    AddWords,
    GroupCreate,
    WordIndexResponse,
    GroupResponse,
    GroupWordResponse,
    WordOccurrenceResponse,
)
from app.database.db import get_db
from app.services.groups import GroupService


router = APIRouter(prefix="/groups", tags=["groups"])


@router.get("", response_model=list[GroupResponse])
def get_groups(db: Session = Depends(get_db)) -> list[GroupResponse]:
    groups = GroupService(db).get_all()
    return [GroupResponse.model_validate(group, from_attributes=True) for group in groups]


@router.post("", response_model=GroupResponse)
def create_group(payload: GroupCreate, db: Session = Depends(get_db)) -> GroupResponse:
    try:
        group = GroupService(db).create(payload.name)
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))

    return GroupResponse.model_validate(group, from_attributes=True)


@router.post("/{group_id}/words", response_model=list[GroupWordResponse])
def add_group_words(
    group_id: int,
    payload: AddWords,
    db: Session = Depends(get_db),
) -> list[GroupWordResponse]:
    try:
        members = GroupService(db).add_words(group_id, payload.words)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return [
        GroupWordResponse.model_validate(member, from_attributes=True)
        for member in members
    ]


@router.get("/{group_id}/occurrences", response_model=list[WordOccurrenceResponse])
def get_group_occurrences(group_id: int, db: Session = Depends(get_db)) -> list[WordOccurrenceResponse]:
    try:
        rows = GroupService(db).get_occurrences(group_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return [WordOccurrenceResponse(**row) for row in rows]


@router.get("/{group_id}/index", response_model=list[WordIndexResponse])
def get_group_index(group_id: int, db: Session = Depends(get_db)) -> list[dict[str, object]]:
    try:
        return GroupService(db).get_index(group_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

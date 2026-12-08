from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.schemas import AprioriResponse
from app.database.db import get_db
from app.services.data_mining import DataMiningService


router = APIRouter(prefix="/data-mining", tags=["data-mining"])


@router.get("/apriori", response_model=AprioriResponse)
def get_apriori_results(
    min_support: float = Query(0.1, gt=0, le=1),
    min_confidence: float = Query(0.5, gt=0, le=1),
    max_size: int = Query(3, ge=2, le=5),
    document_id: int | None = None,
    db: Session = Depends(get_db),
) -> AprioriResponse:
    return DataMiningService(db).apriori(
        min_support=min_support,
        min_confidence=min_confidence,
        max_size=max_size,
        document_id=document_id,
    )

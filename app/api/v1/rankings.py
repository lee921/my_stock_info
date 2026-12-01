"""板块排名接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.v1.serializers import ranking_to_response
from app.schemas.money_flow import RankingResponse
from app.services import acceleration_service, ranking_service

router = APIRouter(prefix="/sectors/ranking", tags=["rankings"])


@router.get("/inflow", response_model=RankingResponse, summary="主力净流入排名")
def rank_inflow(
    sector_type: str | None = Query(None),
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> RankingResponse:
    return ranking_to_response(ranking_service.rank_sectors(db, "inflow", sector_type, limit))


@router.get("/outflow", response_model=RankingResponse, summary="主力净流出排名")
def rank_outflow(
    sector_type: str | None = Query(None),
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> RankingResponse:
    return ranking_to_response(ranking_service.rank_sectors(db, "outflow", sector_type, limit))


@router.get("/acceleration", response_model=RankingResponse, summary="资金增速排名")
def rank_acceleration(
    window: int = Query(5, description="窗口分钟数，如 5/15/30"),
    sector_type: str | None = Query(None),
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> RankingResponse:
    data = acceleration_service.rank_by_acceleration(db, window, sector_type, limit)
    data["kind"] = "acceleration"
    return ranking_to_response(data, kind="acceleration")

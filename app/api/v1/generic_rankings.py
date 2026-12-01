"""涨跌幅、资金占比、成交额排名接口（与资金进出排名同一服务，独立路由便于前端复用）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.v1.serializers import ranking_to_response
from app.schemas.money_flow import RankingResponse
from app.services import ranking_service

router = APIRouter(prefix="/sectors/ranking", tags=["rankings"])


@router.get("/change", response_model=RankingResponse, summary="涨跌幅排名")
def rank_change(
    direction: str = Query("up", pattern="^(up|down)$"),
    sector_type: str | None = Query(None),
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> RankingResponse:
    kind = "change_up" if direction == "up" else "change_down"
    return ranking_to_response(ranking_service.rank_sectors(db, kind, sector_type, limit))


@router.get("/ratio", response_model=RankingResponse, summary="主力净流入占比排名")
def rank_ratio(
    sector_type: str | None = Query(None),
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> RankingResponse:
    return ranking_to_response(ranking_service.rank_sectors(db, "ratio", sector_type, limit))


@router.get("/amount", response_model=RankingResponse, summary="成交额排名")
def rank_amount(
    sector_type: str | None = Query(None),
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> RankingResponse:
    return ranking_to_response(ranking_service.rank_sectors(db, "amount", sector_type, limit))

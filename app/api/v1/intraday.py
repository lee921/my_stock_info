"""板块分时/多周期趋势接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.repositories import sector_repo
from app.services import intraday_service

router = APIRouter(prefix="/sectors", tags=["intraday"])


@router.get("/{code}/trend", summary="板块多周期趋势（分时 / 5/15/30 分钟 / 日频）")
def sector_trend(
    code: str,
    granularity: str = Query(
        "1m",
        pattern="^(1m|5m|15m|30m|daily)$",
        description="1m 分时、5m/15m/30m 聚合、daily 日频",
    ),
    db: Session = Depends(get_db),
) -> dict:
    if sector_repo.get_sector(db, code) is None:
        raise HTTPException(status_code=404, detail=f"板块不存在: {code}")
    return intraday_service.intraday_trend(db, code, granularity)


@router.get("/intraday/availability", summary="分钟级数据可用性")
def intraday_availability(db: Session = Depends(get_db)) -> dict:
    return intraday_service.availability(db)

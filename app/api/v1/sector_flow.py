"""板块资金流向接口。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.money_flow import SectorFlowHistoryResponse, SectorMoneyFlowResponse
from app.services import money_flow_service

router = APIRouter(prefix="/sectors", tags=["money-flow"])


@router.get(
    "/{code}/money-flow",
    response_model=SectorMoneyFlowResponse,
    summary="获取板块最新资金流向与窗口增量",
)
def get_sector_money_flow(code: str, db: Session = Depends(get_db)) -> SectorMoneyFlowResponse:
    data = money_flow_service.latest_money_flow(db, code)
    if data is None:
        raise HTTPException(status_code=404, detail=f"板块不存在: {code}")
    return SectorMoneyFlowResponse(**data)


@router.get(
    "/{code}/money-flow/history",
    response_model=SectorFlowHistoryResponse,
    summary="获取板块历史资金变化",
)
def get_sector_money_flow_history(
    code: str,
    start: datetime | None = Query(None, description="起始时间（含）"),
    end: datetime | None = Query(None, description="结束时间（含）"),
    limit: int = Query(500, ge=1, le=5000),
    db: Session = Depends(get_db),
) -> SectorFlowHistoryResponse:
    data = money_flow_service.flow_history(db, code, start=start, end=end, limit=limit)
    if data is None:
        raise HTTPException(status_code=404, detail=f"板块不存在: {code}")
    return SectorFlowHistoryResponse(**data)

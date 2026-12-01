"""个股资金接口（依赖个股资金快照，第二阶段能力）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.repositories import money_flow_repo

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/{code}/money-flow", summary="获取个股资金流向快照")
def get_stock_money_flow(
    code: str,
    market: str = Query("SZ", description="SH / SZ / BJ"),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> dict:
    records = money_flow_repo.stock_flow_history(db, code, market, limit)
    return {
        "stock_code": code,
        "market": market,
        "count": len(records),
        "points": [
            {
                "record_time": r.record_time,
                "main_net_inflow": float(r.main_net_inflow) if r.main_net_inflow is not None else None,
                "main_net_ratio": float(r.main_net_ratio) if r.main_net_ratio is not None else None,
                "super_large_net": float(r.super_large_net) if r.super_large_net is not None else None,
                "large_net": float(r.large_net) if r.large_net is not None else None,
            }
            for r in records
        ],
        "message": None if records else "暂无个股资金快照；请先运行个股资金采集任务",
    }

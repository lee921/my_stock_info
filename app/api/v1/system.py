"""系统状态接口：数据新鲜度、采集任务状态、健康检查。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import SectorInfo, SectorMoneyFlow, SectorStockRelation, StockInfo
from app.repositories import money_flow_repo
from app.services import freshness_service

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health", summary="健康检查")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(select(1))
    return {"status": "ok"}


@router.get("/stats", summary="数据统计")
def stats(db: Session = Depends(get_db)) -> dict:
    def count(model):
        return db.scalar(select(func.count()).select_from(model)) or 0

    return {
        "sectors": count(SectorInfo),
        "stocks": count(StockInfo),
        "current_relations": db.scalar(
            select(func.count())
            .select_from(SectorStockRelation)
            .where(SectorStockRelation.is_current.is_(True))
        )
        or 0,
        "flow_snapshots": count(SectorMoneyFlow),
    }


@router.get("/jobs", summary="最近采集任务运行状态")
def jobs(limit: int = 50, db: Session = Depends(get_db)) -> dict:
    runs = money_flow_repo.recent_runs(db, limit)
    return {
        "count": len(runs),
        "items": [
            {
                "job_name": r.job_name,
                "status": r.status,
                "started_at": r.started_at,
                "finished_at": r.finished_at,
                "rows_written": r.rows_written,
                "is_market_time": r.is_market_time,
                "message": r.message,
                "error": r.error,
            }
            for r in runs
        ],
    }


@router.get("/freshness", summary="数据新鲜度")
def freshness(db: Session = Depends(get_db)) -> dict:
    """数据新鲜度。

    注意：latest_trade_date 是数据所属交易日（日频数据恒为 00:00），
    latest_collected_at 才是本系统采集入库的时间，判断新鲜度看后者。
    """
    latest = db.scalar(
        select(SectorMoneyFlow).order_by(SectorMoneyFlow.record_time.desc()).limit(1)
    )
    latest_run = money_flow_repo.recent_runs(db, 1)
    evaluation = freshness_service.evaluate(
        latest.record_time if latest else None,
        latest.collected_at if latest else None,
    )
    return {
        "latest_trade_date": latest.trade_date if latest else None,
        "latest_record_time": latest.record_time if latest else None,
        "latest_collected_at": latest.collected_at if latest else None,
        "is_stale": evaluation["is_stale"],
        "lag_seconds": evaluation["lag_seconds"],
        "message": evaluation["message"],
        "latest_job": latest_run[0].job_name if latest_run else None,
        "latest_job_status": latest_run[0].status if latest_run else None,
        "latest_job_finished_at": latest_run[0].finished_at if latest_run else None,
    }

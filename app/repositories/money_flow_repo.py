"""个股资金快照与采集运行记录读写。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import CollectRun, StockMoneyFlow
from app.sources.eastmoney.schemas import parse_dt


def upsert_stock_flow(db: Session, data: dict) -> bool:
    record_time = parse_dt(data.get("record_time"))
    if record_time is None:
        return False
    row = {
        "stock_code": data["stock_code"],
        "market": data["market"],
        "record_time": record_time,
        "trade_date": record_time,
        "main_net_inflow": data.get("main_net_inflow"),
        "main_net_ratio": data.get("main_net_ratio"),
        "super_large_net": data.get("super_large_net"),
        "large_net": data.get("large_net"),
        "source_time": record_time,
        "source": data.get("source", "eastmoney"),
    }
    stmt = insert(StockMoneyFlow).values(row)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_stock_flow_time",
        set_={
            "main_net_inflow": stmt.excluded.main_net_inflow,
            "super_large_net": stmt.excluded.super_large_net,
            "large_net": stmt.excluded.large_net,
        },
    )
    db.execute(stmt)
    db.commit()
    return True


def stock_flow_history(db: Session, stock_code: str, market: str, limit: int = 200):
    return list(
        db.scalars(
            select(StockMoneyFlow)
            .where(StockMoneyFlow.stock_code == stock_code, StockMoneyFlow.market == market)
            .order_by(StockMoneyFlow.record_time.desc())
            .limit(limit)
        )
    )


def start_run(db: Session, job_name: str, is_market_time: bool = False) -> int:
    run = CollectRun(
        job_name=job_name, status="running", is_market_time=is_market_time
    )
    db.add(run)
    db.commit()
    return run.id


def finish_run(
    db: Session,
    run_id: int,
    status: str,
    rows_written: int = 0,
    message: str | None = None,
    error: str | None = None,
) -> None:
    run = db.get(CollectRun, run_id)
    if run is None:
        return
    run.status = status
    run.finished_at = datetime.now()
    run.rows_written = rows_written
    run.message = (message or "")[:1024] or None
    run.error = (error or "")[:2048] or None
    db.commit()


def recent_runs(db: Session, limit: int = 50):
    return list(
        db.scalars(select(CollectRun).order_by(CollectRun.started_at.desc()).limit(limit))
    )


def last_success_run(db: Session, job_name: str) -> CollectRun | None:
    return db.scalar(
        select(CollectRun)
        .where(CollectRun.job_name == job_name, CollectRun.status == "success")
        .order_by(CollectRun.finished_at.desc())
        .limit(1)
    )

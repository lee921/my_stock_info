"""板块资金服务：最新资金、历史序列、窗口分析。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.repositories import sector_repo
from app.services import analysis_service
from app.services.series import flow_series_from_records


def _series_for(db: Session, sector_code: str) -> list[dict]:
    records = sector_repo.flow_history(db, sector_code)
    return flow_series_from_records(records)


def latest_money_flow(db: Session, sector_code: str) -> dict | None:
    sector = sector_repo.get_sector(db, sector_code)
    if sector is None:
        return None
    series = _series_for(db, sector_code)
    if not series:
        return {
            "sector_code": sector_code,
            "sector_name": sector.sector_name,
            "record_time": None,
            "main_net_inflow": None,
            "main_net_ratio": None,
            "amount": None,
            "change_pct": None,
            "windows": [],
            "data_source": sector.source,
            "source_time": None,
            "message": "暂无资金数据，等待采集任务运行",
        }
    latest_record = sector_repo.latest_flow_for(db, sector_code)
    series_type = analysis_service.series_granularity(series)
    analysis = analysis_service.build_flow_analysis(
        sector_code,
        series,
        sector_name=sector.sector_name,
        main_net_ratio=float(latest_record.main_net_ratio) if latest_record and latest_record.main_net_ratio is not None else None,
        amount=float(latest_record.amount) if latest_record and latest_record.amount is not None else None,
        data_source=sector.source,
    )
    return {
        "sector_code": analysis.sector_code,
        "sector_name": analysis.sector_name,
        "record_time": analysis.record_time,
        "main_net_inflow": analysis.main_net_inflow,
        "main_net_ratio": analysis.main_net_ratio,
        "amount": analysis.amount,
        "change_pct": analysis.change_pct,
        "windows": [
            {
                "minutes": w.minutes,
                "delta": w.delta,
                "speed_per_min": w.speed_per_min,
                "positive": w.positive,
            }
            for w in analysis.windows
        ],
        "consecutive_inflow_windows": analysis.consecutive_inflow_windows,
        "series_granularity": series_type,
        "super_large_net": float(latest_record.super_large_net) if latest_record and latest_record.super_large_net is not None else None,
        "large_net": float(latest_record.large_net) if latest_record and latest_record.large_net is not None else None,
        "medium_net": float(latest_record.medium_net) if latest_record and latest_record.medium_net is not None else None,
        "small_net": float(latest_record.small_net) if latest_record and latest_record.small_net is not None else None,
        "data_source": analysis.data_source,
        "source_time": latest_record.source_time if latest_record else None,
    }


def flow_history(
    db: Session,
    sector_code: str,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = 500,
) -> dict | None:
    sector = sector_repo.get_sector(db, sector_code)
    if sector is None:
        return None
    records = sector_repo.flow_history(db, sector_code, start=start, end=end)
    records = records[-limit:]
    return {
        "sector_code": sector_code,
        "sector_name": sector.sector_name,
        "count": len(records),
        "points": [
            {
                "record_time": r.record_time,
                "main_net_inflow": float(r.main_net_inflow) if r.main_net_inflow is not None else None,
                "main_net_ratio": float(r.main_net_ratio) if r.main_net_ratio is not None else None,
                "super_large_net": float(r.super_large_net) if r.super_large_net is not None else None,
                "large_net": float(r.large_net) if r.large_net is not None else None,
                "medium_net": float(r.medium_net) if r.medium_net is not None else None,
                "small_net": float(r.small_net) if r.small_net is not None else None,
            }
            for r in records
        ],
    }

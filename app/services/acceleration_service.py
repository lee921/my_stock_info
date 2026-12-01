"""资金增速排名（文档 5.1/5.2）：按最近窗口资金增量的速度排序。"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.repositories import sector_repo
from app.services import analysis_service
from app.services.series import flow_series_from_records


def rank_by_acceleration(
    db: Session,
    window_minutes: int = 5,
    sector_type: str | None = None,
    limit: int = 20,
) -> dict:
    """对每个板块取最近窗口（默认 5 分钟）的资金增量速度，降序排名。

    数据不足（历史点少于 2 个）的板块跳过，并在结果中标注 sample_insufficient。
    """
    sectors = sector_repo.list_sectors(db, sector_type=sector_type)
    items: list[dict] = []
    insufficient = 0

    for sector in sectors:
        records = sector_repo.flow_history(db, sector.sector_code)
        series = flow_series_from_records(records)
        if len(series) < 2:
            insufficient += 1
            continue
        windows = analysis_service.compute_windows(series, [window_minutes])
        win = windows[0] if windows else None
        if win is None or win.speed_per_min is None:
            insufficient += 1
            continue
        items.append(
            {
                "sector_code": sector.sector_code,
                "sector_name": sector.sector_name,
                "sector_type": sector.sector_type,
                "window_minutes": window_minutes,
                "window_delta": win.delta,
                "speed_per_min": win.speed_per_min,
                "positive": win.positive,
            }
        )

    items.sort(key=lambda x: x["speed_per_min"], reverse=True)
    items = items[:limit]
    for idx, item in enumerate(items, start=1):
        item["rank"] = idx

    message = None
    if not items:
        message = (
            "资金增量排名需要至少两个时间点的累计资金快照；"
            "当前分钟级资金数据不足（数据源受限），排名暂不可用。"
        )
    return {
        "window_minutes": window_minutes,
        "sector_type": sector_type,
        "count": len(items),
        "insufficient_sectors": insufficient,
        "items": items,
        "message": message,
    }

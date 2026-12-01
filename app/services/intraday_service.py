"""板块分时/分钟级趋势服务。

提供三种粒度：
- minute：当日分钟级（来自 sector_minute_quote）
- minute_agg：把分钟数据聚合为 5/15/30 分钟
- daily：日频历史（来自 sector_money_flow）

分钟数据源在当前网络不可用时，明确返回 availability 与原因，前端据此提示，
绝不把日频数据伪装成分钟序列。
"""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.logger import get_logger
from app.repositories import sector_repo
from app.sources.eastmoney.schemas import TZ

log = get_logger(__name__)

SUPPORTED_AGGREGATES = (5, 15, 30)
UNAVAILABLE_HINT = (
    "分钟级数据暂不可用：东方财富 push2his 接口对当前出口 IP 做了 TLS 层封锁"
    "（握手成功但立即断连）。日频数据正常。更换网络或部署到可访问该接口的服务器后，"
    "运行 scripts/collect_minute.py 即可获得分时曲线。"
)


def _to_naive(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=None) if dt.tzinfo else dt


def minute_series(db: Session, sector_code: str, day: datetime | None = None) -> list[dict]:
    """取某交易日的分钟行情序列。day 为空时取库中最新一天。"""
    records = sector_repo.minute_quotes(db, sector_code, limit=2000)
    if not records:
        return []
    if day is None:
        day = records[-1].trade_date
    day_naive = _to_naive(day)
    return [
        {
            "time": r.bar_time,
            "close": float(r.close_price) if r.close_price is not None else None,
            "amount": float(r.amount) if r.amount is not None else None,
            "volume": float(r.volume) if r.volume is not None else None,
        }
        for r in records
        if r.trade_date == day_naive
    ]


def aggregate(points: list[dict], minutes: int) -> list[dict]:
    """把分钟序列按 N 分钟聚合。

    聚合规则：
    - close 取区间内最后一个值
    - amount/volume 取区间求和
    - 时间取区间末点，保证与真实时间轴对齐
    """
    if minutes <= 1 or not points:
        return points

    buckets: dict[datetime, dict] = {}
    for p in points:
        t: datetime = p["time"]
        # 以当日 00:00 为基准向下取整到 N 分钟
        base = t.replace(hour=0, minute=0, second=0, microsecond=0)
        idx = int((t - base).total_seconds() // (minutes * 60))
        key = base + timedelta(minutes=idx * minutes)
        bucket = buckets.setdefault(
            key,
            {"time": key, "close": None, "amount": 0.0, "volume": 0.0, "count": 0},
        )
        bucket["close"] = p["close"]
        if p["amount"] is not None:
            bucket["amount"] = (bucket["amount"] or 0) + p["amount"]
        if p["volume"] is not None:
            bucket["volume"] = (bucket["volume"] or 0) + p["volume"]
        bucket["count"] += 1

    result = []
    for key in sorted(buckets):
        b = buckets[key]
        result.append(
            {
                "time": key,
                "close": b["close"],
                "amount": round(b["amount"], 2) if b["amount"] else None,
                "volume": round(b["volume"], 2) if b["volume"] else None,
            }
        )
    return result


def intraday_trend(
    db: Session, sector_code: str, granularity: str = "1m"
) -> dict:
    """分时趋势。granularity: 1m / 5m / 15m / 30m / daily。"""
    if granularity == "daily":
        return _daily_trend(db, sector_code)

    minutes = int(granularity.rstrip("m")) if granularity.endswith("m") else 1
    points = minute_series(db, sector_code)
    if not points:
        return {
            "granularity": granularity,
            "available": False,
            "points": [],
            "message": UNAVAILABLE_HINT,
        }

    if minutes > 1:
        points = aggregate(points, minutes)

    return {
        "granularity": granularity,
        "available": True,
        "trade_date": points[0]["time"].date().isoformat() if points else None,
        "points": [
            {
                "time": p["time"].isoformat(),
                "close": p["close"],
                "amount": p["amount"],
                "volume": p["volume"],
            }
            for p in points
        ],
        "message": None,
    }


def _daily_trend(db: Session, sector_code: str) -> dict:
    records = sector_repo.flow_history(db, sector_code)
    points = [
        {
            "time": r.record_time.isoformat(),
            "time_label": r.record_time.strftime("%m-%d"),
            "close": None,
            "main_net_inflow": float(r.main_net_inflow) if r.main_net_inflow is not None else None,
            "amount": float(r.amount) if r.amount is not None else None,
        }
        for r in records
    ]
    return {
        "granularity": "daily",
        "available": bool(points),
        "points": points,
        "message": None if points else "暂无日频资金历史",
    }


def availability(db: Session) -> dict:
    """分钟级数据的整体可用性（供前端提示）。"""
    from sqlalchemy import func, select

    from app.models import SectorMinuteQuote

    count = db.scalar(select(func.count()).select_from(SectorMinuteQuote)) or 0
    latest = db.scalar(select(func.max(SectorMinuteQuote.bar_time)))
    return {
        "available": count > 0,
        "rows": count,
        "latest_bar_time": latest,
        "supported_aggregates": list(SUPPORTED_AGGREGATES),
        "message": None if count else UNAVAILABLE_HINT,
        "expected_session_tz": str(TZ),
    }

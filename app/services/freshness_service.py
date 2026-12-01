"""数据新鲜度评估。

系统同时保存三个时间，含义不同，不能混用：
- trade_date / record_time：数据所属的交易日（日频数据为 00:00）
- source_time：数据源标注的更新时间
- collected_at：本系统实际采集入库的时间

界面判断「数据是否新鲜」应以 collected_at 与当前时间的差距为准，
而不是看 record_time 的时分秒——日频数据的 record_time 恒为 00:00，
直接展示成「数据时点 00:00」会让人误以为数据是隔夜旧数据。
"""
from __future__ import annotations

from datetime import datetime, timedelta

from app.sources.eastmoney.schemas import TZ

# 交易时段内超过该时长未更新即视为滞后
STALE_MINUTES_IN_SESSION = 10
# 非交易时段允许的滞后（收盘后不再更新属于正常）
STALE_HOURS_OFF_SESSION = 18


def now_cn() -> datetime:
    return datetime.now(TZ).replace(tzinfo=None)


def evaluate(
    record_time: datetime | None,
    collected_at: datetime | None,
    now: datetime | None = None,
) -> dict:
    """返回数据新鲜度评估结果。"""
    now = now or now_cn()
    if collected_at is None:
        return {
            "is_stale": True,
            "lag_seconds": None,
            "message": "尚无采集记录",
        }

    lag = now - collected_at

    # 交易时段内要求更严格，收盘后数据不再更新是正常现象
    from app.scheduler.trading_calendar import in_trading_session

    threshold = (
        timedelta(minutes=STALE_MINUTES_IN_SESSION)
        if in_trading_session(now.replace(tzinfo=TZ))
        else timedelta(hours=STALE_HOURS_OFF_SESSION)
    )
    is_stale = lag > threshold

    if is_stale:
        message = f"数据已滞后 {_humanize(lag)}（最后采集 {collected_at:%H:%M}）"
    elif record_time is not None and record_time.date() == now.date():
        message = f"今日数据，{_humanize(lag)}前采集"
    elif record_time is not None:
        message = f"数据所属交易日 {record_time:%Y-%m-%d}，{_humanize(lag)}前采集"
    else:
        message = f"{_humanize(lag)}前采集"

    return {
        "is_stale": is_stale,
        "lag_seconds": int(lag.total_seconds()),
        "message": message,
    }


def _humanize(delta: timedelta) -> str:
    seconds = int(delta.total_seconds())
    if seconds < 60:
        return f"{seconds} 秒"
    if seconds < 3600:
        return f"{seconds // 60} 分钟"
    if seconds < 86400:
        return f"{seconds // 3600} 小时"
    return f"{seconds // 86400} 天"

"""交易日历与交易时段判断。

不引入外部交易日历依赖，采用：
- 周末排除；
- 交易时段 9:15-11:35 / 12:55-15:05；
- 节假日通过「数据源 latest TRADE_DATE 是否推进」间接识别，不硬编码。
"""
from __future__ import annotations

from datetime import datetime, time

from app.sources.eastmoney.schemas import TZ

MORNING = (time(9, 15), time(11, 35))
AFTERNOON = (time(12, 55), time(15, 5))


def now_cn() -> datetime:
    return datetime.now(TZ)


def is_weekday(dt: datetime) -> bool:
    return dt.weekday() < 5


def in_trading_session(dt: datetime | None = None) -> bool:
    dt = dt or now_cn()
    if not is_weekday(dt):
        return False
    t = dt.time()
    return MORNING[0] <= t <= MORNING[1] or AFTERNOON[0] <= t <= AFTERNOON[1]

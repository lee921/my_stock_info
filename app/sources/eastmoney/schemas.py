"""数据源标准化数据结构。

所有数值在此层完成「源格式 -> 内部标准格式」的转换：
- 金额统一为人民币元（float）。
- 时间统一为带时区的 datetime。
- 缺失值保持 None，绝不填补。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time
from typing import Any
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Shanghai")
MARKET_MAP = {"0": "SZ", "1": "SH", "2": "BJ", "BJ": "BJ", "SH": "SH", "SZ": "SZ"}


def parse_dt(value: Any) -> datetime | None:
    if value in (None, "", "None"):
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).strip().replace("/", "-")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y%m%d"):
        try:
            dt = datetime.strptime(text[: len(fmt) + 2], fmt)
            return dt.replace(tzinfo=TZ)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text).replace(tzinfo=TZ)
    except ValueError:
        return None


def as_float(value: Any) -> float | None:
    if value in (None, "", "-", "--", "None"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_market(market_code: Any, secucode: str | None = None) -> str | None:
    """市场映射：优先 secucode 后缀，其次 BOARD/TRADE_MARKET_CODE。"""
    if secucode and "." in secucode:
        suffix = secucode.rsplit(".", 1)[-1].upper()
        if suffix in ("SH", "SZ", "BJ"):
            return suffix
    if market_code is None:
        return None
    return MARKET_MAP.get(str(market_code).strip().upper())


@dataclass
class SectorRecord:
    """板块基础信息 + 最新行情 + 资金快照（来源：行业/概念资金报表）。"""

    sector_code: str
    sector_name: str
    sector_type: str  # industry / concept
    quote_time: datetime | None = None
    trade_date: datetime | None = None
    change_pct: float | None = None
    amount: float | None = None
    main_net_inflow: float | None = None
    main_net_ratio: float | None = None
    super_large_net: float | None = None
    large_net: float | None = None
    medium_net: float | None = None
    small_net: float | None = None
    max_netinflow_sec: str | None = None
    source_time: datetime | None = None
    source: str = "eastmoney"
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class ConstituentRecord:
    sector_code: str
    stock_code: str
    stock_name: str
    market: str
    secucode: str | None = None
    is_st: bool = False
    raw: dict[str, Any] = field(default_factory=dict)


def is_trading_session(dt: datetime | None = None) -> bool:
    """A 股交易时段判断（不含节假日日历，节假日在调度器层面用数据重叠判断）。"""
    dt = dt or datetime.now(TZ)
    if dt.weekday() >= 5:
        return False
    t = dt.time()
    return (time(9, 15) <= t <= time(11, 35)) or (time(12, 55) <= t <= time(15, 5))

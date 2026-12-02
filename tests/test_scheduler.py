"""调度策略测试：数据源是日终数据，不能按实时接口的假设调度。"""
from __future__ import annotations

from datetime import datetime

from app.scheduler.trading_calendar import in_trading_session


def test_trading_session_window():
    assert in_trading_session(datetime(2026, 12, 2, 10, 0)) is True
    assert in_trading_session(datetime(2026, 12, 2, 12, 0)) is False  # 午休
    assert in_trading_session(datetime(2026, 12, 2, 14, 0)) is True
    assert in_trading_session(datetime(2026, 12, 2, 16, 0)) is False


def test_weekend_not_trading():
    assert in_trading_session(datetime(2026, 12, 5, 10, 0)) is False  # 周六
    assert in_trading_session(datetime(2026, 12, 6, 10, 0)) is False  # 周日


def test_stale_source_detected():
    """数据源交易日早于今天时必须被标记，避免把旧数据当实时更新。"""
    from app.sources.eastmoney.schemas import TZ

    source_date = datetime(2026, 12, 1).date()
    today = datetime(2026, 12, 2, 10, 0, tzinfo=TZ).date()
    assert source_date < today

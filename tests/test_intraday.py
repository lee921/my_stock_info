"""分钟数据聚合测试。

分钟级源数据在当前网络不可用，但聚合逻辑必须独立可测，
因为一旦数据源恢复，这段代码会直接产出图表数据。
"""
from __future__ import annotations

from datetime import datetime

from app.services.intraday_service import aggregate


def _pts(times_values):
    return [
        {"time": datetime(2026, 12, 1, h, m), "close": v, "amount": a, "volume": vol}
        for (h, m), v, a, vol in times_values
    ]


def test_aggregate_5m_buckets_by_clock():
    pts = _pts(
        [
            ((9, 31), 10.0, 100.0, 1.0),
            ((9, 32), 11.0, 200.0, 2.0),
            ((9, 35), 12.0, 300.0, 3.0),
        ]
    )
    out = aggregate(pts, 5)
    assert len(out) == 2
    # 第一桶 9:30-9:35，收盘价取区间末点
    assert out[0]["time"] == datetime(2026, 12, 1, 9, 30)
    assert out[0]["close"] == 11.0
    assert out[0]["amount"] == 300.0
    assert out[1]["time"] == datetime(2026, 12, 1, 9, 35)
    assert out[1]["close"] == 12.0


def test_aggregate_sums_volume_and_amount():
    pts = _pts([((10, 0), 1.0, 50.0, 5.0), ((10, 1), 2.0, 70.0, 7.0)])
    out = aggregate(pts, 15)
    assert len(out) == 1
    assert out[0]["amount"] == 120.0
    assert out[0]["volume"] == 12.0
    assert out[0]["close"] == 2.0


def test_aggregate_1m_returns_input():
    pts = _pts([((10, 0), 1.0, 10.0, 1.0)])
    assert aggregate(pts, 1) == pts


def test_aggregate_empty():
    assert aggregate([], 5) == []


def test_aggregate_skips_none_amounts_without_crash():
    pts = [
        {"time": datetime(2026, 12, 1, 9, 31), "close": 1.0, "amount": None, "volume": None},
        {"time": datetime(2026, 12, 1, 9, 32), "close": 2.0, "amount": 100.0, "volume": 1.0},
    ]
    out = aggregate(pts, 5)
    assert out[0]["amount"] == 100.0
    assert out[0]["close"] == 2.0

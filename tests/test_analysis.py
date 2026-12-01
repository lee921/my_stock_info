"""资金窗口计算测试：核心是「累计值做差」而非累加。"""
from __future__ import annotations

from datetime import datetime, timedelta

from app.services.analysis_service import compute_windows, consecutive_inflow_windows


def _series(values: list[float], start: datetime | None = None, step_min: int = 1):
    start = start or datetime(2026, 12, 1, 9, 30)
    return [
        {"time": start + timedelta(minutes=i * step_min), "main_net_inflow": v}
        for i, v in enumerate(values)
    ]


def test_five_minute_delta_is_difference_of_cumulative():
    series = _series([100, 110, 120, 130, 140, 150])  # 每分钟 +10
    windows = compute_windows(series, [5])
    assert windows[0].delta == 50  # 150 - 100，而不是累加
    assert windows[0].speed_per_min == 10


def test_window_without_history_is_none():
    series = _series([100, 110])
    windows = compute_windows(series, [30])
    assert windows[0].delta is None
    assert windows[0].positive is None


def test_speed_uses_real_elapsed_time():
    # 时间点间隔 2 分钟；5 分钟窗口取到 <= 目标时刻的最近点，速度用真实跨度计算
    series = _series([100, 120, 140, 160, 180, 200], step_min=2)
    win = compute_windows(series, [5])[0]
    # 最新点 t=10min，目标 t=5min，序列中有 t=4min 的点（值 140）
    assert win.delta == 60  # 200 - 140
    assert abs(win.speed_per_min - 60 / 6) < 1e-9


def test_insufficient_coverage_is_not_faked():
    # 只有 1 分钟历史，却要求 30 分钟窗口：必须返回空值而不是用短片段冒充
    series = _series([100, 110])
    assert compute_windows(series, [30])[0].delta is None


def test_consecutive_inflow_counts_backwards():
    series = _series([100, 90, 95, 100, 105, 110])
    # 最新几段都为正：110-105, 105-100, 100-95 → 第一段 90->95 也为正
    assert consecutive_inflow_windows(series, 1) >= 3


def test_outflow_not_counted_as_positive():
    series = _series([100, 110, 105])
    win = compute_windows(series, [1])[0]
    assert win.delta == -5
    assert win.positive is False


def test_daily_series_has_no_minute_windows():
    """日频序列不得被当作分钟窗口：否则「5 分钟增量」是两日差额，口径错误。"""
    from datetime import datetime as dt
    series = [
        {"time": dt(2026, 11, 27), "main_net_inflow": 100.0},
        {"time": dt(2026, 11, 30), "main_net_inflow": 200.0},
        {"time": dt(2026, 12, 1), "main_net_inflow": 150.0},
    ]
    from app.services.analysis_service import series_granularity
    assert series_granularity(series) == "daily"
    windows = compute_windows(series, [5, 15, 30])
    assert all(w.delta is None for w in windows)


def test_minute_series_detected():
    series = _series([1, 2, 3], step_min=1)
    from app.services.analysis_service import series_granularity
    assert series_granularity(series) == "minute"

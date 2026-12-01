"""资金流向分析：多时间窗口增量、流入速度、连续性。

设计依据（文档 5.2）：
- 接口/快照里保存的是「累计主力净流入」F(t)。
- 窗口增量 = F(now) - F(now - window)，是差值，绝不是把累计值相加。
- 时间戳不均匀时，按真实时间抓取最近的点，并校验偏差容忍度。
"""
from __future__ import annotations

from datetime import datetime, timedelta

from app.core.config import settings
from app.models.money_flow import FlowWindow, SectorFlowAnalysis

# 历史覆盖容忍度：实际时间跨度至少达到窗口的该比例，才认为该窗口有效。
# 否则「30 分钟增量」可能只覆盖 1 分钟数据，会产生误导性的数字。
MIN_COVERAGE_RATIO = 0.5


def _pick_point(series: list[dict], target: datetime) -> dict | None:
    """找出 <= target 的最近点。

    不向未来取点：用未来的点计算「过去窗口」的增量在语义上是错的。
    找不到 target 之前的点时返回 None，由调用方判定窗口无效。
    """
    best_before = None
    for point in series:
        if point["time"] <= target:
            best_before = point
        else:
            break
    return best_before


def series_granularity(series: list[dict]) -> str:
    """判断序列粒度：minute / daily / insufficient。

    以相邻点间隔的中位数为准，<= 10 分钟视为分钟级。
    """
    if len(series) < 2:
        return "insufficient"
    gaps = sorted(
        (series[i]["time"] - series[i - 1]["time"]).total_seconds() / 60
        for i in range(1, len(series))
    )
    return "minute" if gaps[len(gaps) // 2] <= 10 else "daily"


def compute_windows(
    series: list[dict], windows: list[int] | None = None
) -> list[FlowWindow]:
    """series: [{time: datetime, main_net_inflow: float}]，按时间升序。

    只有分钟级序列才计算分钟窗口；日频序列返回空窗口，
    否则「5 分钟增量」实际等于两个交易日之间的差额，属于错误口径。
    """
    windows = windows or settings.windows
    if not series or series_granularity(series) != "minute":
        return [FlowWindow(minutes=w) for w in windows]

    latest = series[-1]
    now_time = latest["time"]
    now_value = latest["main_net_inflow"]
    results: list[FlowWindow] = []

    for w in windows:
        target = now_time - timedelta(minutes=w)
        point = _pick_point(series[:-1], target) if len(series) > 1 else None
        if point is None or point["main_net_inflow"] is None or now_value is None:
            results.append(FlowWindow(minutes=w))
            continue
        # 实际时间跨度，用真实差值计算速度
        elapsed_min = (now_time - point["time"]).total_seconds() / 60.0
        if elapsed_min <= 0:
            results.append(FlowWindow(minutes=w))
            continue
        # 历史覆盖不足：不要用一小段数据冒充整个窗口
        if elapsed_min < w * MIN_COVERAGE_RATIO:
            results.append(FlowWindow(minutes=w))
            continue
        delta = now_value - point["main_net_inflow"]
        speed = delta / elapsed_min
        results.append(
            FlowWindow(
                minutes=w,
                delta=delta,
                speed_per_min=speed,
                positive=delta > 0,
            )
        )
    return results


def consecutive_inflow_windows(series: list[dict], window_minutes: int = 5) -> int:
    """连续多个窗口增量为正的个数（从最新往回数）。"""
    if len(series) < 2:
        return 0
    count = 0
    idx = len(series) - 1
    while idx > 0:
        current = series[idx]
        target = current["time"] - timedelta(minutes=window_minutes)
        prev = _pick_point(series[:idx], target)
        if prev is None or prev["main_net_inflow"] is None or current["main_net_inflow"] is None:
            break
        if current["main_net_inflow"] - prev["main_net_inflow"] > 0:
            count += 1
            idx -= 1
        else:
            break
    return count


def build_flow_analysis(
    sector_code: str,
    series: list[dict],
    sector_name: str | None = None,
    main_net_ratio: float | None = None,
    amount: float | None = None,
    change_pct: float | None = None,
    data_source: str | None = None,
) -> SectorFlowAnalysis:
    windows = compute_windows(series)
    latest = series[-1] if series else None
    return SectorFlowAnalysis(
        sector_code=sector_code,
        sector_name=sector_name,
        record_time=latest["time"].isoformat() if latest else None,
        main_net_inflow=latest["main_net_inflow"] if latest else None,
        main_net_ratio=main_net_ratio,
        amount=amount,
        change_pct=change_pct,
        windows=windows,
        consecutive_inflow_windows=consecutive_inflow_windows(series),
        data_source=data_source,
    )

"""序列转换工具：把数据库快照记录转换为分析层使用的标准序列。

单独成模块，避免仓储层、服务层、分析层互相引入。
"""
from __future__ import annotations

from typing import Any


def flow_series_from_records(records: list[Any]) -> list[dict]:
    """把 SectorMoneyFlow 记录转换为 [{time, main_net_inflow}]，按时间升序，跳过空值。

    只保留 main_net_inflow 非空的点，因为窗口增量计算依赖累计值。
    """
    points = [
        {"time": r.record_time, "main_net_inflow": float(r.main_net_inflow)}
        for r in records
        if r.main_net_inflow is not None and r.record_time is not None
    ]
    points.sort(key=lambda p: p["time"])
    return points

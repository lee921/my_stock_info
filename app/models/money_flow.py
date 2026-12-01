"""业务聚合模型（非表），用于服务层返回资金分析结果。"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class FlowWindow:
    minutes: int
    delta: float | None = None       # 窗口资金增量
    speed_per_min: float | None = None  # 每分钟流入速度
    positive: bool | None = None     # 增量为正


@dataclass
class SectorFlowAnalysis:
    sector_code: str
    sector_name: str | None = None
    record_time: str | None = None
    main_net_inflow: float | None = None
    main_net_ratio: float | None = None
    amount: float | None = None
    change_pct: float | None = None
    windows: list[FlowWindow] = field(default_factory=list)
    consecutive_inflow_windows: int = 0
    data_source: str | None = None
    source_time: str | None = None

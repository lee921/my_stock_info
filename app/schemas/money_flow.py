"""资金流向响应模型。"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class FlowWindowItem(BaseModel):
    minutes: int
    delta: float | None = None
    speed_per_min: float | None = None
    positive: bool | None = None


class SectorMoneyFlowResponse(BaseModel):
    sector_code: str
    sector_name: str | None = None
    record_time: str | None = None
    main_net_inflow: float | None = None
    main_net_ratio: float | None = None
    amount: float | None = None
    change_pct: float | None = None
    windows: list[FlowWindowItem] = []
    consecutive_inflow_windows: int = 0
    # minute：分钟级；daily：日频；insufficient：数据点不足
    series_granularity: str | None = None
    super_large_net: float | None = None
    large_net: float | None = None
    medium_net: float | None = None
    small_net: float | None = None
    data_source: str | None = None
    source_time: datetime | None = None
    message: str | None = None


class FlowPoint(BaseModel):
    record_time: datetime
    main_net_inflow: float | None = None
    main_net_ratio: float | None = None
    super_large_net: float | None = None
    large_net: float | None = None
    medium_net: float | None = None
    small_net: float | None = None


class SectorFlowHistoryResponse(BaseModel):
    sector_code: str
    sector_name: str
    count: int
    points: list[FlowPoint]


class RankingItem(BaseModel):
    sector_code: str
    sector_name: str | None = None
    sector_type: str | None = None
    record_time: datetime | None = None
    main_net_inflow: float | None = None
    main_net_ratio: float | None = None
    amount: float | None = None
    change_pct: float | None = None
    source_time: datetime | None = None
    rank: int | None = None
    # 增速排名字段
    window_minutes: int | None = None
    window_delta: float | None = None
    speed_per_min: float | None = None
    positive: bool | None = None


class RankingResponse(BaseModel):
    kind: str | None = None
    window_minutes: int | None = None
    sector_type: str | None = None
    count: int
    insufficient_sectors: int = 0
    items: list[RankingItem]
    message: str | None = None

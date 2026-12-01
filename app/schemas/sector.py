"""板块相关响应模型。"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import DataState


class SectorItem(BaseModel):
    sector_code: str
    sector_name: str
    sector_type: str
    source: str | None = None
    updated_at: datetime | None = None


class SectorListResponse(BaseModel):
    total: int
    items: list[SectorItem]


class SectorDetail(BaseModel):
    sector_code: str
    sector_name: str
    sector_type: str
    source: str | None = None
    constituent_count: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SectorQuoteResponse(BaseModel):
    sector_code: str
    sector_name: str
    sector_type: str
    quote_time: datetime | None = None
    change_pct: float | None = None
    amount: float | None = None
    data_source: str | None = None
    state: DataState = Field(default_factory=DataState)

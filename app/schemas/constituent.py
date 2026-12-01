"""成分股与个股响应模型。"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class StockItem(BaseModel):
    stock_code: str
    stock_name: str
    market: str
    valid_from: datetime | None = None


class SectorConstituentsResponse(BaseModel):
    sector_code: str
    sector_name: str
    sector_type: str
    total: int
    stocks: list[StockItem]


class StockSectorItem(BaseModel):
    sector_code: str
    sector_name: str
    sector_type: str


class StockDetailResponse(BaseModel):
    stock_code: str
    stock_name: str
    market: str
    secucode: str | None = None
    is_st: bool = False
    sectors: list[StockSectorItem] = []


class StockSectorsResponse(BaseModel):
    stock_code: str
    sectors: list[StockSectorItem] = []


class SharedConstituentsResponse(BaseModel):
    sector_codes: list[str]
    total: int
    stocks: list[dict]

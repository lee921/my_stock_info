"""通用响应结构：分页、错误、状态。"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PageMeta(BaseModel):
    total: int = 0
    page: int = 1
    page_size: int = 20


class PagedResponse(BaseModel, Generic[T]):
    items: list[T] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20


class ErrorResponse(BaseModel):
    code: str
    message: str
    detail: Any | None = None


class DataState(BaseModel):
    """数据新鲜度说明（文档 7 API 要求）。"""

    data_source: str | None = None
    source_time: datetime | None = None
    collected_at: datetime | None = None
    is_stale: bool = False
    message: str | None = None

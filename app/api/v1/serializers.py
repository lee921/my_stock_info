"""API 响应组装工具：把服务层 dict 转换为 Pydantic 模型。"""
from __future__ import annotations

from app.schemas.money_flow import RankingItem, RankingResponse


def ranking_to_response(data: dict, kind: str | None = None) -> RankingResponse:
    return RankingResponse(
        kind=kind or data.get("kind"),
        window_minutes=data.get("window_minutes"),
        sector_type=data.get("sector_type"),
        count=data.get("count", 0),
        insufficient_sectors=data.get("insufficient_sectors", 0),
        items=[RankingItem(**i) for i in data.get("items", [])],
        message=data.get("message"),
    )

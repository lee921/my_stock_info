"""API 路由汇总。"""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    generic_rankings,
    intraday,
    rankings,
    sector_flow,
    sectors,
    stock_flow,
    stocks,
    system,
)

api_router = APIRouter()
api_router.include_router(sectors.router)
api_router.include_router(sector_flow.router)
api_router.include_router(intraday.router)
api_router.include_router(rankings.router)
api_router.include_router(generic_rankings.router)
api_router.include_router(stocks.router)
api_router.include_router(stock_flow.router)
api_router.include_router(system.router)

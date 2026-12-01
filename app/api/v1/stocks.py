"""个股相关接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.constituent import (
    SharedConstituentsResponse,
    StockDetailResponse,
    StockSectorsResponse,
)
from app.services import constituent_service

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/{code}", response_model=StockDetailResponse, summary="获取股票详情")
def get_stock(
    code: str,
    market: str | None = Query(None, description="SH / SZ / BJ"),
    db: Session = Depends(get_db),
) -> StockDetailResponse:
    data = constituent_service.stock_detail(db, code, market)
    if data is None:
        raise HTTPException(status_code=404, detail=f"股票不存在: {code}")
    return StockDetailResponse(**data)


@router.get("/{code}/sectors", response_model=StockSectorsResponse, summary="获取股票所属板块")
def get_stock_sectors(
    code: str,
    market: str | None = Query(None),
    db: Session = Depends(get_db),
) -> StockSectorsResponse:
    return StockSectorsResponse(**constituent_service.stock_sectors(db, code, market))


@router.get(
    "/cons/intersection",
    response_model=SharedConstituentsResponse,
    summary="获取多个板块的共同成分股",
)
def get_shared_constituents(
    codes: str = Query(..., description="板块代码，逗号分隔，如 BK0830,BK0425"),
    db: Session = Depends(get_db),
) -> SharedConstituentsResponse:
    sector_codes = [c.strip() for c in codes.split(",") if c.strip()]
    if len(sector_codes) < 2:
        raise HTTPException(status_code=400, detail="至少提供两个板块代码")
    return SharedConstituentsResponse(**constituent_service.shared_constituents(db, sector_codes))

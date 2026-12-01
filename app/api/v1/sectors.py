"""板块查询相关接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.constituent import SectorConstituentsResponse
from app.schemas.sector import (
    SectorDetail,
    SectorItem,
    SectorListResponse,
    SectorQuoteResponse,
)
from app.services import constituent_service, sector_service

router = APIRouter(prefix="/sectors", tags=["sectors"])


@router.get("", response_model=SectorListResponse, summary="获取行业/概念板块列表")
def list_sectors(
    sector_type: str | None = Query(None, description="industry / concept / region"),
    keyword: str | None = Query(None, description="板块名称模糊搜索"),
    db: Session = Depends(get_db),
) -> SectorListResponse:
    items = sector_service.list_sectors(db, sector_type=sector_type, keyword=keyword)
    return SectorListResponse(total=len(items), items=[SectorItem(**i) for i in items])


@router.get("/{code}", response_model=SectorDetail, summary="获取板块详情")
def get_sector(code: str, db: Session = Depends(get_db)) -> SectorDetail:
    detail = sector_service.get_sector_detail(db, code)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"板块不存在: {code}")
    return SectorDetail(**detail)


@router.get(
    "/{code}/stocks",
    response_model=SectorConstituentsResponse,
    summary="获取板块完整成分股",
)
def get_sector_stocks(code: str, db: Session = Depends(get_db)) -> SectorConstituentsResponse:
    data = constituent_service.sector_constituents(db, code)
    if data is None:
        raise HTTPException(status_code=404, detail=f"板块不存在: {code}")
    return SectorConstituentsResponse(**data)


@router.get("/{code}/quote", response_model=SectorQuoteResponse, summary="获取板块最新行情")
def get_sector_quote(code: str, db: Session = Depends(get_db)) -> SectorQuoteResponse:
    data = sector_service.get_sector_quote(db, code)
    if data is None:
        raise HTTPException(status_code=404, detail=f"板块不存在: {code}")
    return SectorQuoteResponse(**data)

"""成分股查询服务（板块下钻）。"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.repositories import sector_repo, stock_repo


def sector_constituents(db: Session, sector_code: str) -> dict | None:
    sector = sector_repo.get_sector(db, sector_code)
    if sector is None:
        return None
    members = stock_repo.current_constituents(db, sector_code)
    return {
        "sector_code": sector.sector_code,
        "sector_name": sector.sector_name,
        "sector_type": sector.sector_type,
        "total": len(members),
        "stocks": [
            {
                "stock_code": m["stock_code"],
                "stock_name": m["stock_name"],
                "market": m["market"],
                "valid_from": m["valid_from"],
            }
            for m in members
        ],
    }


def stock_detail(db: Session, stock_code: str, market: str | None = None) -> dict | None:
    stock = stock_repo.get_stock(db, stock_code, market)
    if stock is None:
        return None
    sectors = stock_repo.sectors_of_stock(db, stock_code, stock.market)
    return {
        "stock_code": stock.stock_code,
        "stock_name": stock.stock_name,
        "market": stock.market,
        "secucode": stock.secucode,
        "is_st": stock.is_st,
        "sectors": sectors,
    }


def stock_sectors(db: Session, stock_code: str, market: str | None = None) -> dict:
    return {
        "stock_code": stock_code,
        "sectors": stock_repo.sectors_of_stock(db, stock_code, market),
    }


def shared_constituents(db: Session, sector_codes: list[str]) -> dict:
    """多个板块的共同成分股（文档 5.3 / 10.4）。"""
    sets = []
    for code in sector_codes:
        members = stock_repo.current_constituents(db, code)
        sets.append({(m["stock_code"], m["market"]): m for m in members})
    if not sets:
        return {"sector_codes": sector_codes, "total": 0, "stocks": []}
    common_keys = set(sets[0].keys())
    for s in sets[1:]:
        common_keys &= set(s.keys())
    stocks = [
        {
            "stock_code": k[0],
            "market": k[1],
            "stock_name": sets[0][k]["stock_name"],
        }
        for k in sorted(common_keys)
    ]
    return {"sector_codes": sector_codes, "total": len(stocks), "stocks": stocks}

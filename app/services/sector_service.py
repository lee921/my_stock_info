"""板块查询服务。"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.repositories import sector_repo


def list_sectors(db: Session, sector_type: str | None = None, keyword: str | None = None) -> list[dict]:
    rows = sector_repo.list_sectors(db, sector_type=sector_type, keyword=keyword)
    return [
        {
            "sector_code": s.sector_code,
            "sector_name": s.sector_name,
            "sector_type": s.sector_type,
            "source": s.source,
            "updated_at": s.updated_at,
        }
        for s in rows
    ]


def get_sector_detail(db: Session, sector_code: str) -> dict | None:
    sector = sector_repo.get_sector(db, sector_code)
    if sector is None:
        return None
    from app.repositories import stock_repo

    constituents = stock_repo.current_constituents(db, sector_code)
    return {
        "sector_code": sector.sector_code,
        "sector_name": sector.sector_name,
        "sector_type": sector.sector_type,
        "source": sector.source,
        "constituent_count": len(constituents),
        "created_at": sector.created_at,
        "updated_at": sector.updated_at,
    }


def get_sector_quote(db: Session, sector_code: str) -> dict | None:
    sector = sector_repo.get_sector(db, sector_code)
    if sector is None:
        return None
    quote_map = {q["sector_code"]: q for q in sector_repo.latest_quotes(db)}
    flow_map = {f["sector_code"]: f for f in sector_repo.latest_flows(db)}
    quote = quote_map.get(sector_code) or {}
    flow = flow_map.get(sector_code) or {}
    return {
        "sector_code": sector_code,
        "sector_name": sector.sector_name,
        "sector_type": sector.sector_type,
        "quote_time": quote.get("quote_time") or flow.get("record_time"),
        "change_pct": quote.get("change_pct"),
        "amount": quote.get("amount") if quote.get("amount") is not None else flow.get("amount"),
        "source_time": quote.get("source_time") or flow.get("source_time"),
        "data_source": sector.source,
    }

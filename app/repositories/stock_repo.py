"""股票与板块-股票关系读写。

关系维护遵循设计文档 4.3：
- 每日采集成分股快照。
- 新增成分：插入 is_current=true 的关系。
- 移除成分：把 is_current 置 false 并写 valid_to，不删除历史。
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import SectorStockRelation, StockInfo
from app.repositories.bulk import chunks
from app.sources.eastmoney.schemas import ConstituentRecord


def upsert_stocks(db: Session, records: list[ConstituentRecord]) -> int:
    """维护股票主数据（以 stock_code+market 唯一）。"""
    unique: dict[tuple[str, str], ConstituentRecord] = {}
    for r in records:
        unique[(r.stock_code, r.market)] = r
    if not unique:
        return 0
    values = [
        {
            "stock_code": r.stock_code,
            "stock_name": r.stock_name,
            "market": r.market,
            "secucode": r.secucode,
            "is_st": r.is_st,
            "updated_at": datetime.now(),
        }
        for r in unique.values()
    ]
    for batch in chunks(values, columns=6):
        stmt = insert(StockInfo).values(list(batch))
        stmt = stmt.on_conflict_do_update(
            constraint="uq_stock_code_market",
            set_={
                "stock_name": stmt.excluded.stock_name,
                "secucode": stmt.excluded.secucode,
                "is_st": stmt.excluded.is_st,
                "updated_at": stmt.excluded.updated_at,
            },
        )
        db.execute(stmt)
    db.commit()
    return len(values)


def sync_sector_relations(
    db: Session, sector_code: str, records: list[ConstituentRecord]
) -> dict[str, int]:
    """同步某板块当前成分股关系，返回 {added, removed, unchanged}。"""
    incoming = {(r.stock_code, r.market) for r in records}
    existing = list(
        db.scalars(
            select(SectorStockRelation).where(
                SectorStockRelation.sector_code == sector_code,
                SectorStockRelation.is_current.is_(True),
            )
        )
    )
    existing_keys = {(r.stock_code, r.market) for r in existing}

    added = incoming - existing_keys
    removed = existing_keys - incoming
    now = datetime.now()

    if added:
        values = [
            {
                "sector_code": sector_code,
                "stock_code": code,
                "market": market,
                "valid_from": now,
                "is_current": True,
                "updated_at": now,
            }
            for code, market in added
        ]
        for batch in chunks(values, columns=6):
            db.execute(insert(SectorStockRelation).values(list(batch)))

    if removed:
        removed_codes = [c for c, _ in removed]
        for start in range(0, len(removed_codes), 5000):
            slice_codes = removed_codes[start : start + 5000]
            db.execute(
                update(SectorStockRelation)
                .where(
                    SectorStockRelation.sector_code == sector_code,
                    SectorStockRelation.is_current.is_(True),
                    SectorStockRelation.stock_code.in_(slice_codes),
                )
                .values(is_current=False, valid_to=now, updated_at=now)
            )

    db.commit()
    return {
        "added": len(added),
        "removed": len(removed),
        "unchanged": len(incoming & existing_keys),
        "total": len(incoming),
    }


def current_constituents(db: Session, sector_code: str) -> list[dict]:
    stmt = (
        select(
            StockInfo.stock_code,
            StockInfo.stock_name,
            StockInfo.market,
            SectorStockRelation.valid_from,
        )
        .join(
            SectorStockRelation,
            (SectorStockRelation.stock_code == StockInfo.stock_code)
            & (SectorStockRelation.market == StockInfo.market),
        )
        .where(
            SectorStockRelation.sector_code == sector_code,
            SectorStockRelation.is_current.is_(True),
        )
        .order_by(StockInfo.stock_code)
    )
    return [
        {
            "stock_code": code,
            "stock_name": name,
            "market": market,
            "valid_from": valid_from,
        }
        for code, name, market, valid_from in db.execute(stmt)
    ]


def sectors_of_stock(
    db: Session, stock_code: str, market: str | None = None
) -> list[dict]:
    from app.models import SectorInfo

    stmt = (
        select(
            SectorStockRelation.sector_code,
            SectorInfo.sector_name,
            SectorInfo.sector_type,
        )
        .join(SectorInfo, SectorInfo.sector_code == SectorStockRelation.sector_code)
        .where(
            SectorStockRelation.stock_code == stock_code,
            SectorStockRelation.is_current.is_(True),
        )
    )
    if market:
        stmt = stmt.where(SectorStockRelation.market == market)
    return [
        {"sector_code": code, "sector_name": name, "sector_type": stype}
        for code, name, stype in db.execute(stmt)
    ]


def get_stock(db: Session, stock_code: str, market: str | None = None) -> StockInfo | None:
    stmt = select(StockInfo).where(StockInfo.stock_code == stock_code)
    if market:
        stmt = stmt.where(StockInfo.market == market)
    return db.scalar(stmt.limit(1))

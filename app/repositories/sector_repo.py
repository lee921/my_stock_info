"""板块相关数据库读写。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import SectorInfo, SectorMinuteQuote, SectorMoneyFlow, SectorQuote
from app.repositories.bulk import chunks
from app.sources.eastmoney.schemas import SectorRecord


def _dedupe(rows: list[dict], key_fields: tuple[str, ...]) -> list[dict]:
    """按唯一键去重（保留最后一条）。

    数据源可能在同一批次返回重复板块（例如跨层级重复），
    PostgreSQL 的 ON CONFLICT DO UPDATE 不允许同批次内命中同一行两次。
    """
    seen: dict[tuple, dict] = {}
    for row in rows:
        seen[tuple(row[k] for k in key_fields)] = row
    return list(seen.values())


def upsert_sector_info(db: Session, records: list[SectorRecord]) -> int:
    """维护板块主数据（幂等）。"""
    if not records:
        return 0
    values = [
        {
            "sector_code": r.sector_code,
            "sector_name": r.sector_name,
            "sector_type": r.sector_type,
            "source": r.source,
            "updated_at": datetime.now(),
        }
        for r in records
    ]
    values = _dedupe(values, ("sector_code", "sector_type"))
    for batch in chunks(values, columns=5):
        stmt = insert(SectorInfo).values(list(batch))
        stmt = stmt.on_conflict_do_update(
            constraint="uq_sector_code_type",
            set_={
                "sector_name": stmt.excluded.sector_name,
                "source": stmt.excluded.source,
                "updated_at": stmt.excluded.updated_at,
            },
        )
        db.execute(stmt)
    db.commit()
    return len(values)


def upsert_sector_quotes(db: Session, records: list[SectorRecord]) -> int:
    """写入板块行情快照，按 (sector_code, quote_time) 幂等。"""
    rows = []
    for r in records:
        if r.quote_time is None or r.trade_date is None:
            continue
        rows.append(
            {
                "sector_code": r.sector_code,
                "quote_time": r.quote_time,
                "trade_date": r.trade_date,
                "price": None,
                "change_pct": r.change_pct,
                "amount": r.amount,
                "source_time": r.source_time,
                "source": r.source,
            }
        )
    rows = _dedupe(rows, ("sector_code", "quote_time"))
    if not rows:
        return 0
    for batch in chunks(rows, columns=9):
        stmt = insert(SectorQuote).values(list(batch))
        stmt = stmt.on_conflict_do_update(
            constraint="uq_sector_quote_time",
            set_={
                "change_pct": stmt.excluded.change_pct,
                "amount": stmt.excluded.amount,
                "source_time": stmt.excluded.source_time,
                "source": stmt.excluded.source,
            },
        )
        db.execute(stmt)
    db.commit()
    return len(rows)


def upsert_sector_flows(db: Session, records: list[SectorRecord]) -> int:
    """写入板块资金快照，按 (sector_code, record_time) 幂等。"""
    rows = []
    for r in records:
        if r.quote_time is None or r.trade_date is None:
            continue
        rows.append(
            {
                "sector_code": r.sector_code,
                "record_time": r.quote_time,
                "trade_date": r.trade_date,
                "main_net_inflow": r.main_net_inflow,
                "main_net_ratio": r.main_net_ratio,
                "super_large_net": r.super_large_net,
                "large_net": r.large_net,
                "medium_net": r.medium_net,
                "small_net": r.small_net,
                "amount": r.amount,
                "source_time": r.source_time,
                "source": r.source,
            }
        )
    rows = _dedupe(rows, ("sector_code", "record_time"))
    if not rows:
        return 0
    for batch in chunks(rows, columns=13):
        stmt = insert(SectorMoneyFlow).values(list(batch))
        stmt = stmt.on_conflict_do_update(
            constraint="uq_sector_flow_time",
            # 历史回补数据不得覆盖实时快照：只有实时数据才能更新实时数据行
            where=(SectorMoneyFlow.source.like("eastmoney:live"))
            | (stmt.excluded.source.like("eastmoney:live")),
            set_={
                "main_net_inflow": stmt.excluded.main_net_inflow,
                "main_net_ratio": stmt.excluded.main_net_ratio,
                "super_large_net": stmt.excluded.super_large_net,
                "large_net": stmt.excluded.large_net,
                "medium_net": stmt.excluded.medium_net,
                "small_net": stmt.excluded.small_net,
                "amount": stmt.excluded.amount,
                "source_time": stmt.excluded.source_time,
                "source": stmt.excluded.source,
            },
        )
        db.execute(stmt)
    db.commit()
    return len(rows)


def get_sector(db: Session, sector_code: str) -> SectorInfo | None:
    return db.scalar(select(SectorInfo).where(SectorInfo.sector_code == sector_code))


def list_sectors(
    db: Session, sector_type: str | None = None, keyword: str | None = None
) -> list[SectorInfo]:
    stmt = select(SectorInfo)
    if sector_type:
        stmt = stmt.where(SectorInfo.sector_type == sector_type)
    if keyword:
        stmt = stmt.where(SectorInfo.sector_name.ilike(f"%{keyword}%"))
    return list(db.scalars(stmt.order_by(SectorInfo.sector_code)))


def latest_quotes(db: Session, sector_type: str | None = None) -> list[dict]:
    """每个板块的最新行情快照（DISTINCT ON）。"""
    sub = select(
        SectorQuote.sector_code,
        func.max(SectorQuote.quote_time).label("max_time"),
    )
    sub = sub.group_by(SectorQuote.sector_code).subquery()
    stmt = (
        select(SectorQuote, SectorInfo.sector_type, SectorInfo.sector_name)
        .join(sub, (SectorQuote.sector_code == sub.c.sector_code) & (SectorQuote.quote_time == sub.c.max_time))
        .join(SectorInfo, SectorInfo.sector_code == SectorQuote.sector_code)
    )
    if sector_type:
        stmt = stmt.where(SectorInfo.sector_type == sector_type)
    return [
        {
            "sector_code": q.sector_code,
            "sector_name": name,
            "sector_type": stype,
            "quote_time": q.quote_time,
            "price": float(q.price) if q.price is not None else None,
            "change_pct": float(q.change_pct) if q.change_pct is not None else None,
            "amount": float(q.amount) if q.amount is not None else None,
            "source_time": q.source_time,
        }
        for q, stype, name in db.execute(stmt)
    ]


def latest_flows(db: Session, sector_type: str | None = None) -> list[dict]:
    """每个板块的最新资金快照。"""
    sub = select(
        SectorMoneyFlow.sector_code,
        func.max(SectorMoneyFlow.record_time).label("max_time"),
    )
    sub = sub.group_by(SectorMoneyFlow.sector_code).subquery()
    stmt = (
        select(SectorMoneyFlow, SectorInfo.sector_type, SectorInfo.sector_name)
        .join(
            sub,
            (SectorMoneyFlow.sector_code == sub.c.sector_code)
            & (SectorMoneyFlow.record_time == sub.c.max_time),
        )
        .join(SectorInfo, SectorInfo.sector_code == SectorMoneyFlow.sector_code)
    )
    if sector_type:
        stmt = stmt.where(SectorInfo.sector_type == sector_type)
    return [
        {
            "sector_code": f.sector_code,
            "sector_name": name,
            "sector_type": stype,
            "record_time": f.record_time,
            "main_net_inflow": float(f.main_net_inflow) if f.main_net_inflow is not None else None,
            "main_net_ratio": float(f.main_net_ratio) if f.main_net_ratio is not None else None,
            "super_large_net": float(f.super_large_net) if f.super_large_net is not None else None,
            "large_net": float(f.large_net) if f.large_net is not None else None,
            "medium_net": float(f.medium_net) if f.medium_net is not None else None,
            "small_net": float(f.small_net) if f.small_net is not None else None,
            "amount": float(f.amount) if f.amount is not None else None,
            "source_time": f.source_time,
        }
        for f, stype, name in db.execute(stmt)
    ]


def flow_history(
    db: Session, sector_code: str, start: datetime | None = None, end: datetime | None = None
) -> list[SectorMoneyFlow]:
    stmt = select(SectorMoneyFlow).where(SectorMoneyFlow.sector_code == sector_code)
    if start:
        stmt = stmt.where(SectorMoneyFlow.record_time >= start)
    if end:
        stmt = stmt.where(SectorMoneyFlow.record_time <= end)
    return list(db.scalars(stmt.order_by(SectorMoneyFlow.record_time)))


def latest_flow_for(db: Session, sector_code: str) -> SectorMoneyFlow | None:
    return db.scalar(
        select(SectorMoneyFlow)
        .where(SectorMoneyFlow.sector_code == sector_code)
        .order_by(SectorMoneyFlow.record_time.desc())
        .limit(1)
    )


def insert_flows_if_missing(db: Session, records: list[SectorRecord]) -> int:
    """仅当 (sector_code, record_time) 不存在时插入，绝不覆盖已有快照。

    用于历史回补：回补数据可能来自不同接口（口径、单位、时点不同），
    不应覆盖盘中实时采集的快照。返回实际新插入的行数。
    """
    rows = []
    for r in records:
        if r.quote_time is None or r.trade_date is None:
            continue
        rows.append(
            {
                "sector_code": r.sector_code,
                "record_time": r.quote_time,
                "trade_date": r.trade_date,
                "main_net_inflow": r.main_net_inflow,
                "main_net_ratio": r.main_net_ratio,
                "super_large_net": r.super_large_net,
                "large_net": r.large_net,
                "medium_net": r.medium_net,
                "small_net": r.small_net,
                "amount": r.amount,
                "source_time": r.source_time,
                "source": r.source,
            }
        )
    rows = _dedupe(rows, ("sector_code", "record_time"))
    if not rows:
        return 0

    # 先查出已存在的 (sector_code, record_time)，再只插入缺失行。
    # 不用 RETURNING/rowcount 统计，因为批量 ON CONFLICT DO NOTHING 的计数
    # 在不同驱动下不一致，容易被误读为「没写进去」。
    existing: set[tuple[str, object]] = set()
    codes = {r["sector_code"] for r in rows}
    time_range = (min(r["record_time"] for r in rows), max(r["record_time"] for r in rows))
    found = db.execute(
        select(SectorMoneyFlow.sector_code, SectorMoneyFlow.record_time).where(
            SectorMoneyFlow.sector_code.in_(list(codes)),
            SectorMoneyFlow.record_time >= time_range[0],
            SectorMoneyFlow.record_time <= time_range[1],
        )
    ).all()
    existing = {(c, t) for c, t in found}

    missing = [r for r in rows if (r["sector_code"], r["record_time"]) not in existing]
    if not missing:
        return 0

    for batch in chunks(missing, columns=13):
        stmt = (
            insert(SectorMoneyFlow)
            .values(list(batch))
            .on_conflict_do_nothing(constraint="uq_sector_flow_time")
        )
        db.execute(stmt)
    db.commit()
    return len(missing)


def upsert_minute_quotes(db: Session, rows: list[dict]) -> int:
    """写入分钟级行情快照，按 (sector_code, bar_time) 幂等。"""
    if not rows:
        return 0
    rows = _dedupe(rows, ("sector_code", "bar_time"))
    # 每行 13 个字段：sector_code/bar_time/trade_date/period_minutes/open/close/high/low/volume/amount/source(+隐式 id/默认值)
    for batch in chunks(rows, columns=11):
        stmt = insert(SectorMinuteQuote).values(list(batch))
        stmt = stmt.on_conflict_do_update(
            constraint="uq_sector_minute_bar",
            set_={
                "close_price": stmt.excluded.close_price,
                "high_price": stmt.excluded.high_price,
                "low_price": stmt.excluded.low_price,
                "volume": stmt.excluded.volume,
                "amount": stmt.excluded.amount,
            },
        )
        db.execute(stmt)
    db.commit()
    return len(rows)


def minute_quotes(
    db: Session, sector_code: str, since: datetime | None = None, limit: int = 2000
) -> list[SectorMinuteQuote]:
    stmt = select(SectorMinuteQuote).where(SectorMinuteQuote.sector_code == sector_code)
    if since:
        stmt = stmt.where(SectorMinuteQuote.bar_time >= since)
    return list(db.scalars(stmt.order_by(SectorMinuteQuote.bar_time.desc()).limit(limit)))[::-1]


def has_minute_data(db: Session, sector_code: str) -> bool:
    return (
        db.scalar(
            select(func.count())
            .select_from(SectorMinuteQuote)
            .where(SectorMinuteQuote.sector_code == sector_code)
            .limit(1)
        )
        or 0
    ) > 0

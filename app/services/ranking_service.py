"""板块资金排名服务（文档 5.1）。

全部基于「最新快照」在内存排序，板块数量级在千以内，无需额外索引表。
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.repositories import sector_repo

RANK_TYPES = ("inflow", "outflow", "change_up", "change_down", "ratio", "amount")


def _base_rows(db: Session, sector_type: str | None) -> list[dict]:
    quotes = {q["sector_code"]: q for q in sector_repo.latest_quotes(db, sector_type)}
    flows = {f["sector_code"]: f for f in sector_repo.latest_flows(db, sector_type)}
    merged: list[dict] = []
    for code, flow in flows.items():
        quote = quotes.get(code, {})
        merged.append(
            {
                "sector_code": code,
                "sector_name": flow.get("sector_name"),
                "sector_type": flow.get("sector_type"),
                "record_time": flow.get("record_time"),
                "main_net_inflow": flow.get("main_net_inflow"),
                "main_net_ratio": flow.get("main_net_ratio"),
                "amount": flow.get("amount") if flow.get("amount") is not None else quote.get("amount"),
                "change_pct": quote.get("change_pct"),
                "source_time": flow.get("source_time") or quote.get("source_time"),
            }
        )
    for code, quote in quotes.items():
        if code in flows:
            continue
        merged.append(
            {
                "sector_code": code,
                "sector_name": quote.get("sector_name"),
                "sector_type": quote.get("sector_type"),
                "record_time": quote.get("quote_time"),
                "main_net_inflow": None,
                "main_net_ratio": None,
                "amount": quote.get("amount"),
                "change_pct": quote.get("change_pct"),
                "source_time": quote.get("source_time"),
            }
        )
    return merged


def _sort(rows: list[dict], key: str, reverse: bool, limit: int) -> list[dict]:
    filtered = [r for r in rows if r.get(key) is not None]
    filtered.sort(key=lambda r: r[key], reverse=reverse)
    return filtered[:limit]


def rank_sectors(
    db: Session,
    kind: str,
    sector_type: str | None = None,
    limit: int = 20,
) -> dict:
    if kind not in RANK_TYPES:
        raise ValueError(f"不支持的排名类型: {kind}")
    rows = _base_rows(db, sector_type)

    if kind == "inflow":
        ranked = _sort(rows, "main_net_inflow", True, limit)
    elif kind == "outflow":
        ranked = _sort(rows, "main_net_inflow", False, limit)
    elif kind == "change_up":
        ranked = _sort(rows, "change_pct", True, limit)
    elif kind == "change_down":
        ranked = _sort(rows, "change_pct", False, limit)
    elif kind == "ratio":
        ranked = _sort(rows, "main_net_ratio", True, limit)
    else:  # amount
        ranked = _sort(rows, "amount", True, limit)

    for idx, row in enumerate(ranked, start=1):
        row["rank"] = idx
    return {"kind": kind, "sector_type": sector_type, "count": len(ranked), "items": ranked}

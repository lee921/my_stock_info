"""概念板块日频历史资金回补服务。

RPT_FUNDFLOW_BOARD 按交易日分页保存全部概念板块资金。相比逐板块查询，
按「交易日」批量拉取效率更高：一次请求即可获得当日全部板块。
"""
from __future__ import annotations

from app.core.database import get_session_factory
from app.core.logger import get_logger
from app.repositories import sector_repo
from app.sources.eastmoney.client import EastmoneyClient
from app.sources.eastmoney.sector import fetch_flow_board_by_date

log = get_logger(__name__)


async def backfill_concept_history(
    days: int = 20, limit_sectors: int | None = None
) -> dict:
    """回补最近 days 个交易日概念板块资金。

    只写入库中已存在的概念板块，避免引入报表里未登记的历史板块。
    """
    session = get_session_factory()()
    try:
        known = {s.sector_code for s in sector_repo.list_sectors(session, sector_type="concept")}
        if limit_sectors:
            known = set(list(known)[:limit_sectors])

        total = 0
        dates_done: list[str] = []
        async with EastmoneyClient() as client:
            dates = await fetch_flow_board_dates(client, days)
            failures: list[dict] = []
            for trade_date in dates:
                try:
                    raw = await fetch_flow_board_by_date(client, trade_date)
                    records = [r for r in raw if r.sector_code in known]
                    log.info(
                        "backfill_date_fetch",
                        date=trade_date, raw=len(raw), known=len(records), known_set=len(known),
                    )
                    if not records:
                        failures.append({"date": trade_date, "reason": "no known records"})
                        continue
                    # 回补只补缺失交易日，不覆盖盘中实时快照
                    written = sector_repo.insert_flows_if_missing(session, records)
                    total += written
                    dates_done.append(trade_date)
                    log.info("backfill_date_done", date=trade_date, written=written)
                except Exception as exc:  # noqa: BLE001
                    session.rollback()
                    failures.append({"date": trade_date, "reason": str(exc)[:200]})
                    log.warning("backfill_date_failed", date=trade_date, error=str(exc)[:200])

        return {
            "rows_written": total,
            "dates": len(dates_done),
            "date_range": [dates_done[0], dates_done[-1]] if dates_done else [],
            "failures": failures,
        }
    finally:
        session.close()


async def fetch_flow_board_dates(client: EastmoneyClient, days: int) -> list[str]:
    """回溯获取最近 N 个有数据的交易日（升序）。

    按 TRADE_DATE 降序、每页取少量行扫描：报表每个交易日有数百个板块，
    用大 pageSize 只能覆盖当天；逐页扫描才能跨越多日。
    """
    dates: list[str] = []
    seen: set[str] = set()
    page = 1
    page_size = 200
    max_pages = 200  # 安全上限，避免无限翻页

    while len(dates) < days and page <= max_pages:
        data = await client.get_datacenter_report(
            "RPT_FUNDFLOW_BOARD",
            page=page,
            page_size=page_size,
            sort_columns="TRADE_DATE",
            sort_types="-1",
        )
        result = data.get("result") or {}
        rows = result.get("data") or []
        if not rows:
            break
        for row in rows:
            d = str(row.get("TRADE_DATE", ""))[:10]
            if d and d not in seen:
                seen.add(d)
                dates.append(d)
        total = int(result.get("count") or 0)
        if page * page_size >= total:
            break
        page += 1

    return sorted(dates[:days])

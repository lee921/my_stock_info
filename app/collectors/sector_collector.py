"""板块基础信息 + 当日行情/资金采集（P0）。"""
from __future__ import annotations

from app.collectors.base import BaseCollector
from app.core.database import get_session_factory
from app.repositories import sector_repo
from app.sources.eastmoney import fetch_sectors


class SectorCollector(BaseCollector):
    name = "sector_quote_collect"

    def __init__(self, sector_types: tuple[str, ...] = ("industry", "concept")) -> None:
        self.sector_types = sector_types

    async def collect(self, client) -> dict:
        session = get_session_factory()()
        try:
            total_info = total_quotes = total_flows = 0
            by_type: dict[str, int] = {}
            for sector_type in self.sector_types:
                records = await fetch_sectors(client, sector_type)
                by_type[sector_type] = len(records)
                total_info += sector_repo.upsert_sector_info(session, records)
                total_quotes += sector_repo.upsert_sector_quotes(session, records)
                total_flows += sector_repo.upsert_sector_flows(session, records)
            return {
                "rows_written": total_flows,
                "by_type": by_type,
                "quotes": total_quotes,
                "sectors": total_info,
            }
        finally:
            session.close()


class SectorBasicSyncCollector(BaseCollector):
    """盘前同步板块基础信息（名称、类型）。"""

    name = "sector_basic_sync"

    async def collect(self, client) -> dict:
        session = get_session_factory()()
        try:
            total = 0
            by_type: dict[str, int] = {}
            for sector_type in ("industry", "concept"):
                records = await fetch_sectors(client, sector_type)
                by_type[sector_type] = len(records)
                total += sector_repo.upsert_sector_info(session, records)
            return {"rows_written": total, "by_type": by_type}
        finally:
            session.close()

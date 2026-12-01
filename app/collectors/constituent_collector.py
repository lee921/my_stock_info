"""成分股同步采集：抓取全部板块成分股并维护关系历史。"""
from __future__ import annotations

from app.collectors.base import BaseCollector
from app.core.database import get_session_factory
from app.core.logger import get_logger
from app.repositories import sector_repo, stock_repo
from app.sources.eastmoney import fetch_constituents

log = get_logger(__name__)


class ConstituentCollector(BaseCollector):
    name = "constituent_sync"

    async def collect(self, client) -> dict:
        session = get_session_factory()()
        try:
            sectors = sector_repo.list_sectors(session)
            if not sectors:
                return {"rows_written": 0, "message": "无板块基础数据，跳过成分股同步"}

            total_added = total_removed = 0
            processed = failed = 0
            for sector in sectors:
                try:
                    records = await fetch_constituents(client, sector.sector_code)
                    if not records:
                        continue
                    stock_repo.upsert_stocks(session, records)
                    stats = stock_repo.sync_sector_relations(
                        session, sector.sector_code, records
                    )
                    total_added += stats["added"]
                    total_removed += stats["removed"]
                    processed += 1
                except Exception as exc:  # noqa: BLE001
                    failed += 1
                    log.warning(
                        "constituent_sector_failed",
                        sector=sector.sector_code,
                        error=str(exc),
                    )
            return {
                "rows_written": processed,
                "sectors_processed": processed,
                "sectors_failed": failed,
                "relations_added": total_added,
                "relations_removed": total_removed,
            }
        finally:
            session.close()


class SingleSectorConstituentCollector(BaseCollector):
    """按需同步单个板块成分股。"""

    name = "constituent_sync_one"

    def __init__(self, sector_code: str) -> None:
        self.sector_code = sector_code

    async def collect(self, client) -> dict:
        session = get_session_factory()()
        try:
            records = await fetch_constituents(client, self.sector_code)
            if not records:
                return {"rows_written": 0, "message": "接口未返回成分股"}
            stock_repo.upsert_stocks(session, records)
            stats = stock_repo.sync_sector_relations(
                session, self.sector_code, records
            )
            return {"rows_written": stats["total"], **stats}
        finally:
            session.close()

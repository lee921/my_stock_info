"""成分股同步采集：抓取全部板块成分股并维护关系历史。"""
from __future__ import annotations

from app.collectors.base import BaseCollector
from app.core.database import get_session_factory
from app.core.logger import get_logger
from app.models import SectorStockRelation
from app.repositories import sector_repo, stock_repo
from app.sources.eastmoney import fetch_constituents

log = get_logger(__name__)


class ConstituentCollector(BaseCollector):
    """全量同步板块成分股。

    默认全量同步全部板块（约 7 分钟，每日一次可接受）。
    skip_synced=True 时跳过「已经有当前成分股关系」的板块，仅用于中断后续跑。
    注意：每日任务不能用 skip_synced——那样首次全量同步之后，
    每日任务会永久跳过所有板块，成分股变动永远发现不了。
    """

    name = "constituent_sync"

    def __init__(self, skip_synced: bool = False, limit: int | None = None) -> None:
        self.skip_synced = skip_synced
        self.limit = limit

    async def collect(self, client) -> dict:
        from sqlalchemy import distinct, select


        session = get_session_factory()()
        try:
            sectors = sector_repo.list_sectors(session)
            if not sectors:
                return {"rows_written": 0, "message": "无板块基础数据，跳过成分股同步"}

            if self.skip_synced:
                # 仅用于中断续跑：跳过已有当前关系的板块。
                # 每日任务必须用默认值(False)，否则永远发现不了成分股变动。
                done = set(
                    session.execute(
                        select(distinct(SectorStockRelation.sector_code)).where(
                            SectorStockRelation.is_current.is_(True)
                        )
                    ).scalars()
                )
                skipped = len([s for s in sectors if s.sector_code in done])
                sectors = [s for s in sectors if s.sector_code not in done]
                log.info("constituent_sync_skip_done", skipped=skipped, remaining=len(sectors))

            if self.limit:
                sectors = sectors[: self.limit]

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

"""板块基础信息 + 当日行情/资金采集（P0）。"""
from __future__ import annotations

from datetime import datetime

from app.collectors.base import BaseCollector
from app.core.database import get_session_factory
from app.core.logger import get_logger
from app.repositories import sector_repo
from app.sources.eastmoney import fetch_concept_amount_by_date, fetch_sectors
from app.sources.eastmoney.schemas import TZ

log = get_logger(__name__)


class SectorCollector(BaseCollector):
    name = "sector_quote_collect"

    def __init__(self, sector_types: tuple[str, ...] = ("industry", "concept")) -> None:
        self.sector_types = sector_types

    async def collect(self, client) -> dict:
        session = get_session_factory()()
        try:
            total_info = total_quotes = total_flows = 0
            by_type: dict[str, int] = {}
            dates_by_type: dict[str, object] = {}
            for sector_type in self.sector_types:
                records = await fetch_sectors(client, sector_type)
                by_type[sector_type] = len(records)

                # 当日资金报表不含成交额：概念板块从历史报表按交易日补齐
                if sector_type == "concept" and records:
                    trade_date = records[0].trade_date
                    if trade_date is not None:
                        amounts = await fetch_concept_amount_by_date(
                            client, trade_date.strftime("%Y-%m-%d")
                        )
                        filled = 0
                        for r in records:
                            if r.amount is None and r.sector_code in amounts:
                                r.amount = amounts[r.sector_code]
                                filled += 1
                        log.info("concept_amount_filled", filled=filled, total=len(records))

                total_info += sector_repo.upsert_sector_info(session, records)
                total_quotes += sector_repo.upsert_sector_quotes(session, records)
                total_flows += sector_repo.upsert_sector_flows(session, records)

                if records and records[0].trade_date is not None:
                    dates_by_type[sector_type] = records[0].trade_date.date()

            # 数据源是日终数据：盘中调用常返回上一交易日且数值不变。
            # 这种情况不能算「采集到了新数据」，必须显式上报，否则用户会以为在实时更新。
            source_date = max(dates_by_type.values()) if dates_by_type else None
            today = datetime.now(TZ).date()
            is_stale_source = source_date is not None and source_date < today

            message = None
            if is_stale_source:
                message = (
                    f"数据源最新交易日为 {source_date}，今日({today})数据尚未发布。"
                    "该接口为日终数据，通常在收盘后更新。"
                )
                log.warning(
                    "source_not_updated_for_today", source_date=str(source_date), today=str(today)
                )

            return {
                "rows_written": total_flows,
                "by_type": by_type,
                "quotes": total_quotes,
                "sectors": total_info,
                "source_trade_date": str(source_date) if source_date else None,
                "is_stale_source": is_stale_source,
                "message": message,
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

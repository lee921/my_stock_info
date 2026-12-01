"""个股按需采集（P2）：对板块内资金靠前的成分股采集个股资金。"""
from __future__ import annotations

from app.collectors.base import BaseCollector
from app.core.database import get_session_factory
from app.core.logger import get_logger
from app.repositories import money_flow_repo, stock_repo
from app.sources.eastmoney import fetch_stock_flow

log = get_logger(__name__)


class StockFlowCollector(BaseCollector):
    name = "stock_flow_collect"

    def __init__(self, sector_code: str, top_n: int = 20) -> None:
        self.sector_code = sector_code
        self.top_n = top_n

    async def collect(self, client) -> dict:
        session = get_session_factory()()
        try:
            members = stock_repo.current_constituents(session, self.sector_code)
            written = 0
            unavailable = 0
            for member in members[: self.top_n]:
                data = await fetch_stock_flow(
                    client, member["stock_code"], member["market"]
                )
                if data is None:
                    unavailable += 1
                    continue
                if money_flow_repo.upsert_stock_flow(session, data):
                    written += 1
            message = None
            if unavailable and not written:
                message = "个股资金接口当前不可用（网络策略阻断）"
            return {
                "rows_written": written,
                "unavailable": unavailable,
                "message": message,
            }
        finally:
            session.close()

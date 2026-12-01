"""板块分钟级资金采集器（P1）与概念历史资金回补。"""
from __future__ import annotations

from app.collectors.base import BaseCollector
from app.core.database import get_session_factory
from app.core.logger import get_logger
from app.repositories import sector_repo
from app.sources.eastmoney import fetch_sector_flow_history, fetch_sector_flow_kline
from app.sources.eastmoney.client import SourceError
from app.sources.eastmoney.schemas import SectorRecord

log = get_logger(__name__)


class FocusSectorFlowCollector(BaseCollector):
    """对资金排名靠前的板块采集分钟级累计资金序列。

    数据源被阻断时计入 blocked，不产出假数据。
    """

    name = "focus_sector_flow"

    def __init__(self, top_n: int = 20) -> None:
        self.top_n = top_n

    async def collect(self, client) -> dict:
        session = get_session_factory()()
        try:
            flows = [f for f in sector_repo.latest_flows(session) if f["main_net_inflow"] is not None]
            flows.sort(key=lambda x: abs(x["main_net_inflow"]), reverse=True)
            focus = flows[: self.top_n]

            ok = blocked = 0
            for item in focus:
                try:
                    series = await fetch_sector_flow_kline(client, item["sector_code"], limit=240)
                except SourceError:
                    blocked += 1
                    continue
                records = [
                    SectorRecord(
                        sector_code=item["sector_code"],
                        sector_name=item["sector_name"] or "",
                        sector_type=item["sector_type"] or "concept",
                        quote_time=p["time"],
                        trade_date=p["time"].replace(hour=0, minute=0, second=0, microsecond=0),
                        main_net_inflow=p["main_net_inflow"],
                        source_time=p["time"],
                        source="eastmoney:minute",
                    )
                    for p in series
                    if p["main_net_inflow"] is not None
                ]
                if records:
                    sector_repo.insert_flows_if_missing(session, records)
                    ok += 1

            return {
                "rows_written": ok,
                "sectors_ok": ok,
                "sectors_blocked": blocked,
                "message": f"分钟资金接口可用 {ok} 个，被阻断 {blocked} 个",
            }
        finally:
            session.close()


class SectorFlowHistoryCollector(BaseCollector):
    """概念板块日频历史资金回补（逐板块）。"""

    name = "sector_flow_history"

    def __init__(self, sector_codes: list[str] | None = None, limit_sectors: int = 50) -> None:
        self.sector_codes = sector_codes
        self.limit_sectors = limit_sectors

    async def collect(self, client) -> dict:
        session = get_session_factory()()
        try:
            if self.sector_codes:
                codes = self.sector_codes
            else:
                concepts = sector_repo.list_sectors(session, sector_type="concept")
                codes = [c.sector_code for c in concepts[: self.limit_sectors]]

            total = 0
            for code in codes:
                records = await fetch_sector_flow_history(client, code)
                total += sector_repo.insert_flows_if_missing(session, records)
            return {"rows_written": total, "sectors": len(codes)}
        finally:
            session.close()

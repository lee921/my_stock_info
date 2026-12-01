"""板块分钟级行情采集（P1）。

数据源：push2his kline，按板块逐只采集当日分钟 K 线。
该接口在部分网络下被 TLS 层封锁，且以「首次请求放行、后续全拦」的方式限流，
因此：单板块只请求一次，失败即记录，不做密集重试，避免把 IP 打入更深的黑名单。
"""
from __future__ import annotations

from app.collectors.base import BaseCollector
from app.core.database import get_session_factory
from app.core.logger import get_logger
from app.repositories import sector_repo
from app.sources.eastmoney.client import SourceError
from app.sources.eastmoney.intraday import fetch_board_minute_kline

log = get_logger(__name__)


class MinuteQuoteCollector(BaseCollector):
    name = "sector_minute_quote"

    def __init__(self, sector_codes: list[str] | None = None, top_n: int | None = None) -> None:
        self.sector_codes = sector_codes
        self.top_n = top_n

    async def collect(self, client) -> dict:
        session = get_session_factory()()
        try:
            codes = self.sector_codes
            if not codes:
                flows = [f for f in sector_repo.latest_flows(session) if f["main_net_inflow"] is not None]
                flows.sort(key=lambda x: abs(x["main_net_inflow"]), reverse=True)
                if self.top_n:
                    flows = flows[: self.top_n]
                codes = [f["sector_code"] for f in flows]

            ok = blocked = 0
            written = 0
            for code in codes:
                try:
                    points = await fetch_board_minute_kline(client, code, period=1, limit=240)
                except SourceError as exc:
                    blocked += 1
                    log.info("minute_quote_unavailable", sector=code, error=str(exc)[:120])
                    continue
                if not points:
                    blocked += 1
                    continue

                rows = [
                    {
                        "sector_code": code,
                        "bar_time": p["time"].replace(tzinfo=None),
                        "trade_date": p["time"].replace(
                            hour=0, minute=0, second=0, microsecond=0, tzinfo=None
                        ),
                        "period_minutes": 1,
                        "open_price": p["open"],
                        "close_price": p["close"],
                        "high_price": p["high"],
                        "low_price": p["low"],
                        "volume": p["volume"],
                        "amount": p["amount"],
                        "source": "eastmoney:kline",
                    }
                    for p in points
                ]
                written += sector_repo.upsert_minute_quotes(session, rows)
                ok += 1

            message = None
            if ok == 0 and blocked:
                message = (
                    "分钟级接口不可用（push2his 对当前出口 IP 在 TLS 层封锁）。"
                    "已记录失败，未写入任何数据。"
                )
            return {
                "rows_written": written,
                "sectors_ok": ok,
                "sectors_blocked": blocked,
                "message": message,
            }
        finally:
            session.close()

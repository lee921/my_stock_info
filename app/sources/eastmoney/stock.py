"""个股行情与资金（按需采集，第二阶段）。

当前可用的稳定接口：
- RPT_INDUSTRY_FUNDFLOW / RPT_CONCEPT_FUNDFLOW 的成分股资金不在同一报表，
  个股资金通过 RPT_BOARD_CONSTITUENT 关联板块后按板块内排名观察。
- 个股实时资金接口（push2）在本环境被网络层阻断，故此处保留能力，
  并为未来可用的 stock fflow 报表预留结构化入口。
"""
from __future__ import annotations

from app.core.logger import get_logger
from app.sources.eastmoney.client import EastmoneyClient, SourceError

log = get_logger(__name__)


async def fetch_stock_flow(client: EastmoneyClient, stock_code: str, market: str) -> dict | None:
    """按需获取个股资金。数据源不可用时返回 None 并记录，不构造假数据。"""
    secid_market = {"SH": "1", "SZ": "0", "BJ": "0"}.get(market)
    if secid_market is None:
        return None
    try:
        data = await client.request_json(
            "/api/qt/stock/fflow/kline/get",
            params={
                "lmt": 1,
                "klt": 1,
                "secid": f"{secid_market}.{stock_code}",
                "fields1": "f1,f2,f3,f7",
                "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65",
            },
            host_candidates=["push2his.eastmoney.com", "push2.eastmoney.com"],
        )
    except SourceError as exc:
        log.warning("stock_flow_unavailable", stock=stock_code, error=str(exc))
        return None
    inner = (data or {}).get("data") or {}
    klines = inner.get("klines") or []
    if not klines:
        return None
    # 格式：时间,主力净流入,小单,中单,大单,超大单,...
    parts = klines[-1].split(",")
    if len(parts) < 6:
        return None
    return {
        "stock_code": stock_code,
        "market": market,
        "record_time": parts[0],
        "main_net_inflow": _f(parts[1]),
        "small_net": _f(parts[2]),
        "medium_net": _f(parts[3]),
        "large_net": _f(parts[4]),
        "super_large_net": _f(parts[5]),
        "source": "eastmoney",
    }


def _f(value: str) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

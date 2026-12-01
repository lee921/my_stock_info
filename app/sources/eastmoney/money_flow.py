"""板块分钟级资金流向（重点板块趋势）。

数据源：push2his fflow kline（secid=90.BKxxxx）。
该接口在本环境可能被网络策略阻断，调用方需容忍 SourceError。
"""
from __future__ import annotations

from datetime import datetime

from app.core.logger import get_logger
from app.sources.eastmoney.client import EastmoneyClient, SourceError
from app.sources.eastmoney.schemas import TZ, as_float

log = get_logger(__name__)


async def fetch_sector_flow_kline(
    client: EastmoneyClient, sector_code: str, limit: int = 240
) -> list[dict]:
    """返回分钟级累计主力净流入序列 [{time, main_net_inflow}]，按时间升序。"""
    try:
        data = await client.request_json(
            "/api/qt/stock/fflow/kline/get",
            params={
                "lmt": limit,
                "klt": 1,
                "secid": f"90.{sector_code}",
                "fields1": "f1,f2,f3,f7",
                "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65",
            },
            host_candidates=["push2his.eastmoney.com", "push2.eastmoney.com"],
        )
    except SourceError as exc:
        log.warning("sector_kline_unavailable", sector=sector_code, error=str(exc))
        raise

    inner = (data or {}).get("data") or {}
    klines = inner.get("klines") or []
    series: list[dict] = []
    for line in klines:
        parts = line.split(",")
        if len(parts) < 2:
            continue
        try:
            dt = datetime.strptime(parts[0], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
        except ValueError:
            continue
        series.append({"time": dt, "main_net_inflow": as_float(parts[1])})
    return series

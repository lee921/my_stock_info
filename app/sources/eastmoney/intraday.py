"""板块分钟级行情与资金采集。

可用接口（实测结论见 doc/11-数据源实测记录.md）：
- `/api/qt/stock/kline/get`：板块 1/5/15/30/60 分钟 K 线，含成交量与成交额。
  它不含资金流分档，资金分钟级仍依赖 `fflow/kline`。
- `/api/qt/stock/fflow/kline/get`：板块分钟级累计资金（主力/大/中/小单）。

注意：push2his 在部分网络环境下会对出口 IP 做 TLS 层封锁（握手成功但立即断连），
调用方必须容忍不可用，并且绝不构造假数据。
"""
from __future__ import annotations

from datetime import datetime

from app.core.logger import get_logger
from app.sources.eastmoney.client import EastmoneyClient, SourceError
from app.sources.eastmoney.schemas import TZ, as_float

log = get_logger(__name__)

# 板块 secid 前缀固定为 90
SECID_PREFIX = "90"


def board_secid(sector_code: str) -> str:
    return f"{SECID_PREFIX}.{sector_code}"


def _parse_minute(text: str) -> datetime | None:
    try:
        return datetime.strptime(text, "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    except ValueError:
        return None


async def fetch_board_minute_kline(
    client: EastmoneyClient, sector_code: str, period: int = 1, limit: int = 240
) -> list[dict]:
    """获取板块分钟 K 线（行情 + 成交额）。

    period 取值：1 / 5 / 15 / 30 / 60（分钟），101 表示日线。
    返回 [{time, open, close, high, low, volume, amount}]，按时间升序。
    """
    data = await client.request_json(
        "/api/qt/stock/kline/get",
        params={
            "secid": board_secid(sector_code),
            "klt": period,
            "fqt": 1,
            "lmt": limit,
            "end": "20500101",
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58",
        },
        host_candidates=["push2his.eastmoney.com", "push2.eastmoney.com"],
    )
    inner = (data or {}).get("data") or {}
    klines = inner.get("klines") or []

    points: list[dict] = []
    for line in klines:
        parts = line.split(",")
        if len(parts) < 7:
            continue
        ts = _parse_minute(parts[0])
        if ts is None:
            continue
        points.append(
            {
                "time": ts,
                "open": as_float(parts[1]),
                "close": as_float(parts[2]),
                "high": as_float(parts[3]),
                "low": as_float(parts[4]),
                "volume": as_float(parts[5]),
                "amount": as_float(parts[6]),
            }
        )
    points.sort(key=lambda p: p["time"])
    return points


async def fetch_board_minute_flow(
    client: EastmoneyClient, sector_code: str, limit: int = 240
) -> list[dict]:
    """获取板块分钟级累计资金流（含超大/大/中/小单）。

    返回 [{time, main_net_inflow, small_net, medium_net, large_net, super_large_net}]，按时间升序。
    """
    data = await client.request_json(
        "/api/qt/stock/fflow/kline/get",
        params={
            "lmt": limit,
            "klt": 1,
            "secid": board_secid(sector_code),
            "fields1": "f1,f2,f3,f7",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65",
        },
        host_candidates=["push2his.eastmoney.com", "push2.eastmoney.com"],
    )
    inner = (data or {}).get("data") or {}
    klines = inner.get("klines") or []

    points: list[dict] = []
    for line in klines:
        parts = line.split(",")
        if len(parts) < 6:
            continue
        ts = _parse_minute(parts[0])
        if ts is None:
            continue
        points.append(
            {
                "time": ts,
                "main_net_inflow": as_float(parts[1]),
                "small_net": as_float(parts[2]),
                "medium_net": as_float(parts[3]),
                "large_net": as_float(parts[4]),
                "super_large_net": as_float(parts[5]),
            }
        )
    points.sort(key=lambda p: p["time"])
    return points


async def probe_intraday_available(client: EastmoneyClient) -> dict:
    """探测分钟级接口可用性，用于界面提示与健康检查。"""
    result = {"kline": False, "fflow": False, "detail": []}
    try:
        pts = await fetch_board_minute_kline(client, "BK0695", period=1, limit=3)
        result["kline"] = bool(pts)
        if not pts:
            result["detail"].append("kline 返回空数据")
    except SourceError as exc:
        result["detail"].append(f"kline 不可用：{exc}")

    try:
        pts = await fetch_board_minute_flow(client, "BK0695", limit=3)
        result["fflow"] = bool(pts)
        if not pts:
            result["detail"].append("fflow 返回空数据")
    except SourceError as exc:
        result["detail"].append(f"fflow 不可用：{exc}")

    return result

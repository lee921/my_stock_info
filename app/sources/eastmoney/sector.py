"""板块列表与板块资金/行情（行业 + 概念）。

数据源：datacenter-web
- RPT_INDUSTRY_FUNDFLOW：行业板块当日资金与涨跌幅
- RPT_CONCEPT_FUNDFLOW：概念板块当日资金与涨跌幅
- RPT_FUNDFLOW_BOARD：概念板块日频历史资金（用于历史回补）
"""
from __future__ import annotations

from app.core.logger import get_logger
from app.sources.eastmoney.client import EastmoneyClient
from app.sources.eastmoney.schemas import SectorRecord, as_float, parse_dt

log = get_logger(__name__)

REPORT_BY_TYPE = {
    "industry": "RPT_INDUSTRY_FUNDFLOW",
    "concept": "RPT_CONCEPT_FUNDFLOW",
}


# RPT_FUNDFLOW_BOARD 的金额字段单位为「万元」，而 RPT_*_FUNDFLOW（当日）
# 返回「元」。适配层统一换算为元，避免同一张表混用两种单位。
BOARD_HISTORY_UNIT_TO_YUAN = 10000.0


def _yuan_from_wan(value) -> float | None:
    v = as_float(value)
    return v * BOARD_HISTORY_UNIT_TO_YUAN if v is not None else None


def _parse_fundflow_row(row: dict, sector_type: str) -> SectorRecord:
    trade_date = parse_dt(row.get("TRADE_DATE"))
    return SectorRecord(
        sector_code=str(row.get("BOARD_CODE") or "").strip(),
        sector_name=str(row.get("BOARD_NAME") or "").strip(),
        sector_type=sector_type,
        # 报表只有交易日，则把快照时间记为采集日收盘前的时间点
        quote_time=trade_date,
        trade_date=trade_date,
        change_pct=as_float(row.get("CHANGE_RATE")),
        amount=None,  # 该报表不含成交额
        main_net_inflow=as_float(row.get("NET_INFLOW")),
        main_net_ratio=as_float(row.get("NET_INFLOW_RATIO")),
        super_large_net=as_float(row.get("SUPERDEAL_NET")),
        large_net=as_float(row.get("BIGDEAL_NET")),
        medium_net=as_float(row.get("MIDDEAL_NET")),
        small_net=as_float(row.get("SMALLDEAL_NET")),
        max_netinflow_sec=row.get("MAX_NETINFLOW_SEC"),
        source_time=trade_date,
        source="eastmoney:live",
        raw=row,
    )


async def fetch_latest_trade_date(client: EastmoneyClient, sector_type: str) -> str | None:
    """取报表中最新交易日（YYYY-MM-DD），用于只拉取当日数据。"""
    report = REPORT_BY_TYPE.get(sector_type)
    if report is None:
        raise ValueError(f"不支持的板块类型: {sector_type}")
    data = await client.get_datacenter_report(
        report,
        page=1,
        page_size=1,
        sort_columns="TRADE_DATE",
        sort_types="-1",
    )
    rows = (data.get("result") or {}).get("data") or []
    if not rows:
        return None
    trade_date = parse_dt(rows[0].get("TRADE_DATE"))
    return trade_date.strftime("%Y-%m-%d") if trade_date else None


async def fetch_sectors(client: EastmoneyClient, sector_type: str) -> list[SectorRecord]:
    """获取某一类型（industry/concept）全部板块的当日资金与行情。

    行业报表是历史全量（含多年日频），必须先确定最新交易日再过滤，
    否则会一次拉取十万级历史行。
    """
    report = REPORT_BY_TYPE.get(sector_type)
    if report is None:
        raise ValueError(f"不支持的板块类型: {sector_type}")

    latest_date = await fetch_latest_trade_date(client, sector_type)
    filter_expr = f"(TRADE_DATE='{latest_date}')" if latest_date else None

    records: list[SectorRecord] = []
    page = 1
    page_size = 500
    while True:
        data = await client.get_datacenter_report(
            report,
            page=page,
            page_size=page_size,
            filter_expr=filter_expr,
            sort_columns="NET_INFLOW",
            sort_types="-1",
        )
        result = data["result"]
        rows = result.get("data") or []
        for row in rows:
            rec = _parse_fundflow_row(row, sector_type)
            if rec.sector_code and rec.sector_name:
                records.append(rec)
        total = int(result.get("count") or 0)
        if not rows or page * page_size >= total:
            break
        page += 1

    log.info("fetched_sectors", sector_type=sector_type, count=len(records))
    return records


async def fetch_sector_flow_history(
    client: EastmoneyClient, sector_code: str, page_size: int = 60
) -> list[SectorRecord]:
    """获取概念板块日频历史资金（RPT_FUNDFLOW_BOARD）。行业板块历史暂不提供。"""
    records: list[SectorRecord] = []
    page = 1
    while True:
        data = await client.get_datacenter_report(
            "RPT_FUNDFLOW_BOARD",
            page=page,
            page_size=page_size,
            filter_expr=f'(BOARD_CODE1="{sector_code}")',
            sort_columns="TRADE_DATE",
            sort_types="-1",
        )
        result = data["result"]
        rows = result.get("data") or []
        for row in rows:
            trade_date = parse_dt(row.get("TRADE_DATE"))
            records.append(
                SectorRecord(
                    sector_code=str(row.get("BOARD_CODE1") or sector_code),
                    sector_name=str(row.get("BOARD_NAME") or ""),
                    sector_type="concept",
                    quote_time=trade_date,
                    trade_date=trade_date,
                    amount=_yuan_from_wan(row.get("AMOUNT")),
                    main_net_inflow=_yuan_from_wan(row.get("NET_INFLOW")),
                    main_net_ratio=as_float(row.get("INFLOW_RATIO")),
                    super_large_net=_yuan_from_wan(row.get("SUPERDEAL_AMOUNT")),
                    large_net=_yuan_from_wan(row.get("BIGDEAL_AMOUNT")),
                    medium_net=_yuan_from_wan(row.get("MIDDEAL_AMOUNT")),
                    small_net=_yuan_from_wan(row.get("SMALLDEAL_AMOUNT")),
                    source_time=trade_date,
                    raw=row,
                )
            )
        total = int(result.get("count") or 0)
        if not rows or page * page_size >= total:
            break
        page += 1
    return records


async def fetch_flow_board_by_date(
    client: EastmoneyClient, trade_date: str, page_size: int = 500
) -> list[SectorRecord]:
    """按交易日批量获取概念板块资金（RPT_FUNDFLOW_BOARD）。"""
    records: list[SectorRecord] = []
    page = 1
    while True:
        data = await client.get_datacenter_report(
            "RPT_FUNDFLOW_BOARD",
            page=page,
            page_size=page_size,
            filter_expr=f"(TRADE_DATE='{trade_date}')",
        )
        result = data["result"]
        rows = result.get("data") or []
        for row in rows:
            trade_date_dt = parse_dt(row.get("TRADE_DATE"))
            records.append(
                SectorRecord(
                    sector_code=str(row.get("BOARD_CODE1") or ""),
                    sector_name=str(row.get("BOARD_NAME") or ""),
                    sector_type="concept",
                    quote_time=trade_date_dt,
                    trade_date=trade_date_dt,
                    amount=_yuan_from_wan(row.get("AMOUNT")),
                    main_net_inflow=_yuan_from_wan(row.get("NET_INFLOW")),
                    main_net_ratio=as_float(row.get("INFLOW_RATIO")),
                    super_large_net=_yuan_from_wan(row.get("SUPERDEAL_AMOUNT")),
                    large_net=_yuan_from_wan(row.get("BIGDEAL_AMOUNT")),
                    medium_net=_yuan_from_wan(row.get("MIDDEAL_AMOUNT")),
                    small_net=_yuan_from_wan(row.get("SMALLDEAL_AMOUNT")),
                    source_time=trade_date_dt,
                    source="eastmoney:history",
                    raw=row,
                )
            )
        total = int(result.get("count") or 0)
        if not rows or page * page_size >= total:
            break
        page += 1
    return [r for r in records if r.sector_code]


async def fetch_concept_amount_by_date(
    client: EastmoneyClient, trade_date: str, page_size: int = 500
) -> dict[str, float]:
    """按交易日获取概念板块成交额，返回 {sector_code: 成交额(元)}。

    当日的行业/概念资金报表都不含成交额，只有 RPT_FUNDFLOW_BOARD 有 AMOUNT 字段，
    且单位为万元，这里统一换算为元。
    """
    amounts: dict[str, float] = {}
    page = 1
    while True:
        data = await client.get_datacenter_report(
            "RPT_FUNDFLOW_BOARD",
            page=page,
            page_size=page_size,
            filter_expr=f"(TRADE_DATE='{trade_date}')",
        )
        result = data["result"]
        rows = result.get("data") or []
        for row in rows:
            code = str(row.get("BOARD_CODE1") or "")
            amount = _yuan_from_wan(row.get("AMOUNT"))
            if code and amount is not None:
                amounts[code] = amount
        total = int(result.get("count") or 0)
        if not rows or page * page_size >= total:
            break
        page += 1
    return amounts

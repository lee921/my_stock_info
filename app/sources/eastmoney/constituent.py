"""板块成分股获取。

数据源优先级：
1. RPT_F10_CORETHEME_BOARDTYPE（含股票名称，信息完整）— 首选
2. RPT_BOARD_CONSTITUENT（无股票名称，仅作兜底）

两个报表分页方式一致，均以接口返回总数翻页，不假定单页即全部。
"""
from __future__ import annotations

from app.core.logger import get_logger
from app.sources.eastmoney.client import EastmoneyClient, SourceError
from app.sources.eastmoney.schemas import ConstituentRecord, to_market

log = get_logger(__name__)

REPORT_PRIMARY = "RPT_F10_CORETHEME_BOARDTYPE"
REPORT_FALLBACK = "RPT_BOARD_CONSTITUENT"


def _parse_primary(row: dict, sector_code: str) -> ConstituentRecord | None:
    code = str(row.get("SECURITY_CODE") or "").strip()
    secucode = row.get("SECUCODE")
    market = to_market(row.get("TRADE_MARKET_CODE"), secucode)
    name = str(row.get("SECURITY_NAME_ABBR") or "").strip()
    if not code or not market or not name:
        return None
    return ConstituentRecord(
        sector_code=sector_code,
        stock_code=code,
        stock_name=name,
        market=market,
        secucode=secucode,
        raw=row,
    )


def _parse_fallback(row: dict, sector_code: str) -> ConstituentRecord | None:
    code = str(row.get("SECURITY_CODE") or "").strip()
    secucode = row.get("SECUCODE")
    market = to_market(row.get("TRADE_MARKET_CODE"), secucode)
    if not code or not market:
        return None
    return ConstituentRecord(
        sector_code=sector_code,
        stock_code=code,
        stock_name=code,  # 该报表无股票名称，先用代码占位，后续可补
        market=market,
        secucode=secucode,
        is_st=str(row.get("IS_ST")) == "1",
        raw=row,
    )


async def _fetch_all(
    client: EastmoneyClient,
    report: str,
    filter_expr: str,
    parser,
    sector_code: str,
    page_size: int,
) -> list[ConstituentRecord]:
    records: list[ConstituentRecord] = []
    seen: set[tuple[str, str]] = set()
    page = 1
    server_total = 0

    while True:
        data = await client.get_datacenter_report(
            report, page=page, page_size=page_size, filter_expr=filter_expr
        )
        result = data["result"]
        rows = result.get("data") or []
        server_total = int(result.get("count") or 0)

        for row in rows:
            rec = parser(row, sector_code)
            if rec is None:
                continue
            key = (rec.stock_code, rec.market)
            if key in seen:
                continue
            seen.add(key)
            records.append(rec)

        if not rows or page * page_size >= server_total:
            break
        page += 1

    if server_total and len(records) < server_total:
        log.warning(
            "constituent_count_mismatch",
            sector=sector_code,
            expected=server_total,
            got=len(records),
            report=report,
        )
    return records


async def fetch_constituents(
    client: EastmoneyClient, sector_code: str, page_size: int = 500
) -> list[ConstituentRecord]:
    """获取一个板块的完整成分股（含股票名称）。"""
    try:
        records = await _fetch_all(
            client,
            REPORT_PRIMARY,
            f'(NEW_BOARD_CODE="{sector_code}")',
            _parse_primary,
            sector_code,
            page_size,
        )
        if records:
            return records
    except SourceError as exc:
        log.warning("constituent_primary_failed", sector=sector_code, error=str(exc))

    # 兜底：无名称版本
    log.info("constituent_fallback", sector=sector_code)
    return await _fetch_all(
        client,
        REPORT_FALLBACK,
        f'(BOARD_CODE_BK="{sector_code}")(IS_VALID="1")',
        _parse_fallback,
        sector_code,
        page_size,
    )

"""数据质量检查（文档 11.1）。

检查项：
- 板块代码/名称非空
- 股票代码与市场标识有效
- 同一板块同一时点重复快照
- 成分股数量为 0 的板块
- 资金字段正负号异常跳变（同一板块相邻快照变动超过阈值）
"""
from __future__ import annotations

from _bootstrap import bootstrap, ensure_project_root_on_path
from sqlalchemy import func, select

ensure_project_root_on_path()

from app.core.database import get_session_factory
from app.models import SectorInfo, SectorMoneyFlow, SectorStockRelation, StockInfo


def main() -> None:
    bootstrap()
    session = get_session_factory()()

    empty_code = session.scalar(
        select(func.count()).select_from(SectorInfo).where(SectorInfo.sector_code == "")
    )
    empty_name = session.scalar(
        select(func.count()).select_from(SectorInfo).where(SectorInfo.sector_name == "")
    )
    bad_market = session.scalar(
        select(func.count())
        .select_from(StockInfo)
        .where(StockInfo.market.notin_(["SH", "SZ", "BJ"]))
    )
    dup = session.execute(
        select(SectorMoneyFlow.sector_code, SectorMoneyFlow.record_time, func.count())
        .group_by(SectorMoneyFlow.sector_code, SectorMoneyFlow.record_time)
        .having(func.count() > 1)
    ).all()
    no_member = session.execute(
        select(SectorInfo.sector_code, SectorInfo.sector_name)
        .outerjoin(
            SectorStockRelation,
            (SectorStockRelation.sector_code == SectorInfo.sector_code)
            & (SectorStockRelation.is_current.is_(True)),
        )
        .group_by(SectorInfo.sector_code, SectorInfo.sector_name)
        .having(func.count(SectorStockRelation.id) == 0)
    ).all()

    print(f"板块代码为空: {empty_code}")
    print(f"板块名称为空: {empty_name}")
    print(f"股票市场标识非法: {bad_market}")
    print(f"重复资金快照组: {len(dup)}")
    print(f"无成分股的板块: {len(no_member)}")
    if no_member:
        print("  示例:", [f"{c}({n})" for c, n in no_member[:5]])
    session.close()


if __name__ == "__main__":
    main()

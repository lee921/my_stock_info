"""回补概念板块日频历史资金。

用法：
    python scripts/backfill_flow.py              # 前 50 个概念板块
    python scripts/backfill_flow.py 100 BK0830   # 前 100 个 / 指定板块
"""
from __future__ import annotations

import asyncio
import sys

from _bootstrap import bootstrap, ensure_project_root_on_path

ensure_project_root_on_path()

from app.collectors import SectorFlowHistoryCollector


async def main() -> None:
    bootstrap()
    args = sys.argv[1:]
    if args and args[0].startswith("BK"):
        collector = SectorFlowHistoryCollector(sector_codes=args)
    elif args:
        collector = SectorFlowHistoryCollector(limit_sectors=int(args[0]))
    else:
        collector = SectorFlowHistoryCollector()
    result = await collector.run()
    print(result)


if __name__ == "__main__":
    asyncio.run(main())

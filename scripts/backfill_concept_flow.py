"""回补概念板块日频历史资金（RPT_FUNDFLOW_BOARD）。

该报表按交易日归档，可回补多个交易日，为「资金趋势」提供真实历史序列。
仅覆盖概念板块（行业板块无对应历史报表）。

用法：
    python scripts/backfill_concept_flow.py          # 最近 20 个交易日，全部概念板块
    python scripts/backfill_concept_flow.py 60       # 最近 60 个交易日
    python scripts/backfill_concept_flow.py 60 100   # 最近 60 个交易日，仅前 100 个概念板块
"""
from __future__ import annotations

import asyncio
import sys

from _bootstrap import bootstrap, ensure_project_root_on_path

ensure_project_root_on_path()

from app.services.history_backfill import backfill_concept_history  # noqa: E402


async def main() -> None:
    bootstrap()
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    result = await backfill_concept_history(days=days, limit_sectors=limit or None)
    print(result)


if __name__ == "__main__":
    asyncio.run(main())

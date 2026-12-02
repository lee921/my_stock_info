"""同步板块成分股并维护关系历史。

用法：
    python scripts/sync_constituents.py              # 全量同步全部板块
    python scripts/sync_constituents.py BK0830       # 指定板块
    python scripts/sync_constituents.py --resume     # 续跑：跳过已有成分股的板块
    python scripts/sync_constituents.py --limit 100  # 只处理前 N 个板块
"""
from __future__ import annotations

import asyncio
import sys

from _bootstrap import bootstrap, ensure_project_root_on_path

ensure_project_root_on_path()

from app.collectors import ConstituentCollector, SingleSectorConstituentCollector  # noqa: E402


async def main() -> None:
    bootstrap()
    args = sys.argv[1:]
    resume = "--resume" in args
    limit = None
    if "--limit" in args:
        limit = int(args[args.index("--limit") + 1])
    codes = [a for a in args if a.startswith("BK")]

    if codes:
        for code in codes:
            print(await SingleSectorConstituentCollector(code).run())
        return

    print(await ConstituentCollector(skip_synced=resume, limit=limit).run())


if __name__ == "__main__":
    asyncio.run(main())

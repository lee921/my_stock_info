"""同步全部板块成分股并维护关系历史。

用法：
    python scripts/sync_constituents.py            # 全部板块
    python scripts/sync_constituents.py BK0830     # 指定板块
"""
from __future__ import annotations

import asyncio
import sys

from _bootstrap import bootstrap, ensure_project_root_on_path

ensure_project_root_on_path()

from app.collectors import ConstituentCollector, SingleSectorConstituentCollector


async def main() -> None:
    bootstrap()
    code = sys.argv[1] if len(sys.argv) > 1 else None
    collector = SingleSectorConstituentCollector(code) if code else ConstituentCollector()
    result = await collector.run()
    print(result)


if __name__ == "__main__":
    asyncio.run(main())

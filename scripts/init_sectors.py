"""首次初始化：采集板块列表与当日资金/行情。"""
from __future__ import annotations

import asyncio

from _bootstrap import bootstrap, ensure_project_root_on_path

ensure_project_root_on_path()

from app.collectors import SectorCollector


async def main() -> None:
    bootstrap()
    result = await SectorCollector().run()
    print(result)


if __name__ == "__main__":
    asyncio.run(main())

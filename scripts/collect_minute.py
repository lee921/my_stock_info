"""采集板块分钟级行情（数据源可用时）。

用法：
    python scripts/collect_minute.py                # 资金排名前 50 个板块
    python scripts/collect_minute.py --top 200      # 前 200 个
    python scripts/collect_minute.py BK0695 BK0830  # 指定板块

注意：push2his 在部分网络下被 TLS 层封锁，此时脚本会记录失败并明确提示，
不会写入任何假数据。
"""
from __future__ import annotations

import asyncio
import sys

from _bootstrap import bootstrap, ensure_project_root_on_path

ensure_project_root_on_path()

from app.collectors import MinuteQuoteCollector  # noqa: E402


async def main() -> None:
    bootstrap()
    args = sys.argv[1:]
    top = None
    if "--top" in args:
        top = int(args[args.index("--top") + 1])
    codes = [a for a in args if a.startswith("BK")]

    if codes:
        result = await MinuteQuoteCollector(sector_codes=codes).run()
    else:
        result = await MinuteQuoteCollector(top_n=top or 50).run()
    print(result)


if __name__ == "__main__":
    asyncio.run(main())

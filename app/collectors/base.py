"""采集器基类：统一运行记录、异常捕获与数据源会话。"""
from __future__ import annotations

from typing import Any

from app.core.database import get_session_factory
from app.core.logger import get_logger
from app.repositories import money_flow_repo
from app.sources.eastmoney.client import EastmoneyClient
from app.sources.eastmoney.schemas import is_trading_session

log = get_logger(__name__)


class BaseCollector:
    name: str = "base"

    async def collect(self, client: EastmoneyClient) -> dict[str, Any]:
        raise NotImplementedError

    async def run(self) -> dict[str, Any]:
        """执行采集并记录运行状态；异常不向上抛，避免拖垮调度器。"""
        session = get_session_factory()()
        market_time = is_trading_session()
        run_id = money_flow_repo.start_run(session, self.name, market_time)
        try:
            async with EastmoneyClient() as client:
                result = await self.collect(client)
            rows = int(result.get("rows_written", 0))
            money_flow_repo.finish_run(
                session, run_id, "success", rows, message=result.get("message")
            )
            log.info("collector_success", job=self.name, **{k: v for k, v in result.items() if k != "message"})
            return {"status": "success", **result}
        except Exception as exc:  # noqa: BLE001
            money_flow_repo.finish_run(
                session, run_id, "failed", error=f"{type(exc).__name__}: {exc}"
            )
            log.error("collector_failed", job=self.name, error=str(exc))
            return {"status": "failed", "error": str(exc)}
        finally:
            session.close()

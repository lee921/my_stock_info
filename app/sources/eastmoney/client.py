"""东方财富接口统一客户端。

设计要点（对应设计文档 3.1 / 11.2）：
- 业务模块不拼接 URL，只调用语义化方法。
- 多域名故障转移：同一路径在多个 host 上尝试。
- 限速 + 并发上限 + 指数退避重试。
- 响应结构校验，字段缺失时返回 None 而不是填假数据。
"""
from __future__ import annotations

import asyncio
import random
import time
from typing import Any

import httpx

from app.core.config import settings
from app.core.logger import get_logger

log = get_logger(__name__)


class SourceError(Exception):
    """数据源不可用或响应异常。"""


class EastmoneyClient:
    def __init__(
        self,
        hosts: list[str] | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        min_interval: float | None = None,
        max_concurrency: int | None = None,
    ) -> None:
        self.hosts = hosts or settings.hosts
        self.timeout = timeout or settings.em_timeout
        self.max_retries = max_retries if max_retries is not None else settings.em_max_retries
        self.min_interval = min_interval if min_interval is not None else settings.em_min_interval
        self._sem = asyncio.Semaphore(max_concurrency or settings.em_max_concurrency)
        self._last_request = 0.0
        self._lock = asyncio.Lock()
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "EastmoneyClient":
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            headers={
                "User-Agent": settings.em_user_agent,
                "Referer": "https://data.eastmoney.com/",
                "Accept": "application/json, text/plain, */*",
            },
            limits=httpx.Limits(max_connections=8, max_keepalive_connections=4),
            follow_redirects=True,
        )
        return self

    async def __aexit__(self, *exc: Any) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _throttle(self) -> None:
        async with self._lock:
            now = time.monotonic()
            wait = self.min_interval - (now - self._last_request)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_request = time.monotonic()

    async def request_json(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        host_candidates: list[str] | None = None,
    ) -> dict[str, Any]:
        """请求 JSON。依次尝试候选 host，每个 host 内部做指数退避重试。"""
        if self._client is None:
            raise RuntimeError("client 未初始化，请使用 async with EastmoneyClient()")

        candidates = host_candidates or self.hosts
        last_error: Exception | None = None

        async with self._sem:
            for attempt in range(self.max_retries):
                for host in candidates:
                    url = f"https://{host}{path}"
                    await self._throttle()
                    try:
                        resp = await self._client.get(url, params=params)
                        if resp.status_code != 200:
                            last_error = SourceError(f"{host} HTTP {resp.status_code}")
                            continue
                        text = resp.text.strip()
                        if not text:
                            last_error = SourceError(f"{host} 空响应")
                            continue
                        return resp.json()
                    except (httpx.HTTPError, ValueError) as exc:
                        last_error = exc
                        log.debug("request_failed", host=host, path=path, error=str(exc))
                        continue
                # 一轮所有 host 都失败 -> 退避
                backoff = min(2 ** attempt * 0.5 + random.random() * 0.3, 8.0)
                log.warning(
                    "request_retry", path=path, attempt=attempt + 1, backoff=round(backoff, 2)
                )
                await asyncio.sleep(backoff)

        raise SourceError(f"请求失败 {path}: {last_error}")

    # ------------------------------------------------------------------ #
    # 语义化方法
    # ------------------------------------------------------------------ #
    async def get_datacenter_report(
        self,
        report_name: str,
        page: int = 1,
        page_size: int = 500,
        filter_expr: str | None = None,
        sort_columns: str | None = None,
        sort_types: str | None = None,
    ) -> dict[str, Any]:
        """东方财富数据中心报表接口（datacenter-web）。"""
        params: dict[str, Any] = {
            "reportName": report_name,
            "columns": "ALL",
            "pageNumber": page,
            "pageSize": page_size,
        }
        if filter_expr:
            params["filter"] = filter_expr
        if sort_columns:
            params["sortColumns"] = sort_columns
        if sort_types:
            params["sortTypes"] = sort_types
        data = await self.request_json(
            "/api/data/v1/get",
            params=params,
            host_candidates=["datacenter-web.eastmoney.com"],
        )
        if not data.get("success", True) or data.get("result") is None:
            message = data.get("message", "报表返回为空")
            if "为空" in message:
                return {"result": {"data": [], "count": 0, "pages": 0}}
            raise SourceError(message)
        return data

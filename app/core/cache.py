"""缓存层：默认进程内 TTL 缓存；配置 REDIS_URL 后切换为 Redis。

业务层只依赖 Cache 接口，便于后续替换存储实现。
"""
from __future__ import annotations

import json
import time
from typing import Any, Optional

from app.core.config import settings
from app.core.logger import get_logger

log = get_logger(__name__)


class Cache:
    async def get(self, key: str) -> Optional[Any]:  # pragma: no cover - interface
        raise NotImplementedError

    async def set(self, key: str, value: Any, ttl: int) -> None:  # pragma: no cover
        raise NotImplementedError

    async def delete(self, key: str) -> None:  # pragma: no cover
        raise NotImplementedError

    async def close(self) -> None:  # pragma: no cover
        return None


class MemoryCache(Cache):
    def __init__(self) -> None:
        self._store: dict[str, tuple[float, Any]] = {}

    async def get(self, key: str) -> Optional[Any]:
        item = self._store.get(key)
        if item is None:
            return None
        expire_at, value = item
        if expire_at < time.monotonic():
            self._store.pop(key, None)
            return None
        return value

    async def set(self, key: str, value: Any, ttl: int) -> None:
        self._store[key] = (time.monotonic() + ttl, value)

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    def clear(self) -> None:
        self._store.clear()


class RedisCache(Cache):
    """Redis 实现；连接失败时自动降级为内存缓存，避免拖垮主流程。"""

    def __init__(self, url: str) -> None:
        import redis.asyncio as aioredis

        self._client = aioredis.from_url(url, decode_responses=True)
        self._fallback = MemoryCache()

    async def get(self, key: str) -> Optional[Any]:
        try:
            raw = await self._client.get(key)
            return json.loads(raw) if raw is not None else None
        except Exception as exc:  # noqa: BLE001
            log.warning("redis_get_failed", error=str(exc))
            return await self._fallback.get(key)

    async def set(self, key: str, value: Any, ttl: int) -> None:
        try:
            await self._client.set(key, json.dumps(value, ensure_ascii=False, default=str), ex=ttl)
        except Exception as exc:  # noqa: BLE001
            log.warning("redis_set_failed", error=str(exc))
            await self._fallback.set(key, value, ttl)

    async def delete(self, key: str) -> None:
        try:
            await self._client.delete(key)
        except Exception:  # noqa: BLE001
            await self._fallback.delete(key)

    async def close(self) -> None:
        try:
            await self._client.aclose()
        except Exception:  # noqa: BLE001
            pass


_cache: Optional[Cache] = None


def get_cache() -> Cache:
    global _cache
    if _cache is None:
        if settings.redis_url:
            log.info("cache_backend", backend="redis")
            _cache = RedisCache(settings.redis_url)
        else:
            log.info("cache_backend", backend="memory")
            _cache = MemoryCache()
    return _cache

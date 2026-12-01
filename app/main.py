"""FastAPI 应用入口。

启动顺序：
1. 配置日志；
2. 初始化数据库（连接/建表）；
3. 注册健康检查与业务路由；
4. 挂载前端静态资源与 SPA 兜底（必须最后，避免吞掉 API 路由）；
5. 可选启动调度器（SCHEDULER_ENABLED=true）。
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.database import dispose, init_db
from app.core.logger import configure_logging, get_logger
from app.core.static_files import mount_frontend
from app.scheduler.jobs import start_scheduler, stop_scheduler

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging(settings.debug)
    init_db()
    if settings.scheduler_enabled:
        start_scheduler()
    log.info("app_started", name=settings.app_name)
    yield
    stop_scheduler()
    dispose()
    log.info("app_stopped")


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="A 股行业/概念板块资金流向监控系统（数据来源：东方财富公开接口）",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"], summary="健康检查")
def health() -> dict:
    return {"status": "ok", "app": settings.app_name}


app.include_router(api_router, prefix=settings.api_prefix)

# 前端必须最后挂载：其 catch-all 路由会匹配所有未命中路径
mount_frontend(app)

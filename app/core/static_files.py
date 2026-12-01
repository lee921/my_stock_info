"""前端静态文件托管。

若 frontend/dist 存在，则挂载为根路径静态资源，并为 SPA 路由做 fallback，
使前后端可以用同一条 uvicorn 进程部署。
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import BASE_DIR
from app.core.logger import get_logger

log = get_logger(__name__)

DIST_DIR = BASE_DIR / "frontend" / "dist"


# 后端已注册的路径前缀：这些路径绝不交给 SPA 兜底
RESERVED_PREFIXES = ("api/", "docs", "redoc", "openapi.json", "health", "assets/")


def _is_reserved(path: str) -> bool:
    return any(path == p.rstrip("/") or path.startswith(p) for p in RESERVED_PREFIXES)


def _registered_paths(app: FastAPI) -> set[str]:
    """收集应用已注册的全部路径模板（去掉路径参数）。

    FastAPI 的 catch-all 路由会在「所有已注册路由之后」参与匹配，
    但 `/health` 这类无参数路径若已在路由表中，仍会被 catch-all 覆盖，
    因此这里显式判断，命中则交给原有路由/404。
    """
    paths = set()
    for route in app.routes:
        path = getattr(route, "path", None)
        if not path:
            continue
        # 去掉路径参数段，便于前缀比较
        normalized = "/".join(seg for seg in path.split("/") if not seg.startswith("{"))
        paths.add("/" + normalized.strip("/"))
    return paths


def mount_frontend(app: FastAPI) -> None:
    if not DIST_DIR.exists():
        log.info("frontend_dist_missing", hint="运行 npm run build 生成 frontend/dist")
        return

    # 静态资源目录（js/css）
    app.mount("/assets", StaticFiles(directory=DIST_DIR / "assets"), name="assets")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(DIST_DIR / "index.html")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str) -> FileResponse:
        """SPA 路由 fallback。

        注意：FastAPI 的 catch-all 会匹配所有未命中路径，包括 `/health`。
        因此保留路径（API、文档、健康检查、静态资源）显式抛 404，
        避免把 JSON 接口错误地返回成 index.html。
        """
        if _is_reserved(full_path):
            raise HTTPException(status_code=404, detail="Not Found")
        # 已注册路由（如 /health）不得被 SPA 兜底吞掉
        if "/" + full_path.strip("/") in _registered_paths(app):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = DIST_DIR / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(DIST_DIR / "index.html")

    log.info("frontend_mounted", dist=str(DIST_DIR))

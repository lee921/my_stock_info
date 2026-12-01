"""数据库连接管理。

生产：DATABASE_URL 指向外部 PostgreSQL。
开发：EMBEDDED_PG=true 时用 pgserver 启动一个嵌入式 PostgreSQL，
      数据目录为 DATA_DIR/pgdata，无需 root、无需预先安装。
"""
from __future__ import annotations

import atexit
from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings
from app.core.logger import get_logger

log = get_logger(__name__)


class Base(DeclarativeBase):
    pass


_engine = None
_SessionLocal: Optional[sessionmaker] = None
_pg_server = None


def _start_embedded_pg() -> str:
    """启动嵌入式 PostgreSQL，返回 SQLAlchemy 连接串。"""
    global _pg_server

    import pgserver

    data_dir = settings.resolved_data_dir / "pgdata"
    data_dir.mkdir(parents=True, exist_ok=True)
    _pg_server = pgserver.get_server(str(data_dir), cleanup_mode=None)
    atexit.register(_stop_embedded_pg)
    uri = _pg_server.get_uri()  # postgresql://postgres:@/postgres?host=/path
    log.info("embedded_postgres_started", data_dir=str(data_dir))
    return uri


def _stop_embedded_pg() -> None:
    global _pg_server
    if _pg_server is not None:
        try:
            _pg_server.cleanup()
        except Exception:  # noqa: BLE001
            pass
        _pg_server = None


def _normalize_url(url: str) -> str:
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def get_engine():
    global _engine
    if _engine is None:
        if settings.db_url:
            url = _normalize_url(settings.db_url)
            log.info("db_connect_external")
        elif settings.embedded_pg:
            url = _normalize_url(_start_embedded_pg())
        else:
            raise RuntimeError("未配置 DATABASE_URL，且 EMBEDDED_PG 未启用")
        kwargs = {"pool_pre_ping": True}
        if url.endswith("?host=") or "host=" in url:
            kwargs["connect_args"] = {}
        _engine = create_engine(url, **kwargs)
    return _engine


def get_session_factory() -> sessionmaker:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=get_engine(), expire_on_commit=False)
    return _SessionLocal


def get_db():
    """FastAPI 依赖：每请求一个会话。"""
    session: Session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    """创建所有表（幂等）。"""
    from app import models  # noqa: F401  确保模型已注册

    Base.metadata.create_all(bind=get_engine())
    log.info("db_schema_ready", tables=len(Base.metadata.tables))


def dispose() -> None:
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None

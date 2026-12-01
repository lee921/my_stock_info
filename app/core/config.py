"""应用配置：全部通过环境变量 / .env 注入。"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"), env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "板块与概念资金流动监控系统"
    api_prefix: str = "/api"
    debug: bool = False

    # ---- 数据库 ----
    database_url: str = ""
    embedded_pg: bool = True
    # 嵌入式 PostgreSQL 数据目录；留空则使用用户数据目录。
    # 项目可能位于 NTFS/FUSE 挂载点，initdb 要求 POSIX 文件语义，故默认不放项目内。
    data_dir: str = ""

    # ---- 缓存 ----
    redis_url: str = ""
    cache_ttl_seconds: int = 5
    ranking_cache_ttl_seconds: int = 5

    # ---- 数据源 ----
    em_base_hosts: str = "datacenter-web.eastmoney.com,push2.eastmoney.com,push2his.eastmoney.com"
    em_timeout: float = 15.0
    em_max_retries: int = 3
    em_min_interval: float = 0.35
    em_max_concurrency: int = 4
    em_user_agent: str = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    )
    em_data_source: str = "eastmoney"

    # ---- 调度 ----
    scheduler_enabled: bool = True
    collect_interval_seconds: int = 30
    constituent_sync_hour: int = 8
    focus_sector_count: int = 20
    timezone: str = "Asia/Shanghai"

    # ---- 业务 ----
    flow_windows_minutes: str = "5,15,30"

    @property
    def db_url(self) -> str:
        return self.database_url

    @property
    def resolved_data_dir(self) -> Path:
        # 注意：环境变量优先于 .env；空字符串会被视为「未设置」。
        if self.data_dir.strip():
            return Path(self.data_dir).expanduser()
        base = os.getenv("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        return Path(base) / "stock_flow"

    @property
    def hosts(self) -> list[str]:
        return [h.strip() for h in self.em_base_hosts.split(",") if h.strip()]

    @property
    def windows(self) -> list[int]:
        return [int(x) for x in self.flow_windows_minutes.split(",") if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

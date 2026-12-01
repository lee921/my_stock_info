"""测试夹具：每次测试会话使用全新的临时嵌入式 PostgreSQL。

必须在导入任何 app 模块之前设置环境变量，因此放在 module 顶层执行。
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# 在导入 app.core.config（带 lru_cache 的 settings 单例）之前设置环境变量，
# 否则会沿用开发环境的 DATA_DIR 连到真实数据库。
_TEST_DATA_DIR = tempfile.mkdtemp(prefix="stockflow_test_")
os.environ["DATA_DIR"] = _TEST_DATA_DIR
os.environ["DATABASE_URL"] = ""
os.environ["EMBEDDED_PG"] = "true"
os.environ["SCHEDULER_ENABLED"] = "false"


@pytest.fixture(scope="session", autouse=True)
def _test_env():
    yield
    # 显式释放连接后再删除临时目录，避免残留 postgres 进程占用
    try:
        from app.core.database import dispose

        dispose()
    except Exception:  # noqa: BLE001
        pass
    shutil.rmtree(_TEST_DATA_DIR, ignore_errors=True)

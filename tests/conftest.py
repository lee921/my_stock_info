"""测试夹具：使用独立临时嵌入式 PostgreSQL，避免污染开发数据。"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session", autouse=True)
def _test_env():
    tmp = tempfile.mkdtemp(prefix="stockflow_test_")
    os.environ["DATA_DIR"] = tmp
    os.environ["DATABASE_URL"] = ""
    os.environ["EMBEDDED_PG"] = "true"
    os.environ["SCHEDULER_ENABLED"] = "false"
    yield

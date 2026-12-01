"""批量写入工具。

PostgreSQL 单条语句的参数上限是 65535。按列数自动计算每批行数，
避免一次性 INSERT ... VALUES 行数过多导致参数超限。
"""
from __future__ import annotations

from typing import Any, Iterable, Sequence

MAX_PARAMS = 60000


def chunks(rows: Sequence[Any], columns: int, max_params: int = MAX_PARAMS) -> Iterable[Sequence[Any]]:
    per_batch = max(1, max_params // max(1, columns))
    for start in range(0, len(rows), per_batch):
        yield rows[start : start + per_batch]

"""贡献度口径保护测试。"""
from __future__ import annotations

from app.services.contribution_service import compute_contribution


def test_positive_sector_flow_gives_ratio():
    result = compute_contribution(100.0, 25.0)
    assert result["contribution_pct"] == 25.0
    assert result["reason"] is None


def test_negative_sector_flow_has_no_ratio():
    result = compute_contribution(-100.0, 25.0)
    assert result["contribution_pct"] is None
    assert "无统计意义" in result["reason"]


def test_missing_data_has_no_ratio():
    assert compute_contribution(None, 25.0)["contribution_pct"] is None

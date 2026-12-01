"""成分股资金贡献度（文档 5.3）。

重要约束：仅在板块主力净流入为正且个股口径可比时给出贡献度，
否则只返回 None 并给出原因，避免把不可比的比值展示为确定性结论。
"""
from __future__ import annotations


def compute_contribution(
    sector_main_net_inflow: float | None,
    stock_main_net_inflow: float | None,
) -> dict:
    if sector_main_net_inflow is None or stock_main_net_inflow is None:
        return {"contribution_pct": None, "reason": "数据缺失"}
    if sector_main_net_inflow <= 0:
        return {
            "contribution_pct": None,
            "reason": "板块主力净流入非正，贡献比例无统计意义",
        }
    return {
        "contribution_pct": stock_main_net_inflow / sector_main_net_inflow * 100,
        "reason": None,
    }

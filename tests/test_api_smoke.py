"""API 冒烟测试：建表、写一条数据、验证接口结构与契约。"""
from __future__ import annotations

from datetime import datetime

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(_test_env):
    from app.core.database import get_session_factory, init_db
    from app.main import app
    from app.models import SectorInfo, SectorMoneyFlow

    init_db()
    session = get_session_factory()()
    # 使用 ZZTEST 前缀而非真实板块代码格式，即使误连开发库也一眼可辨，
    # 且不会与真实板块（BKxxxx）冲突。
    # 幂等：同一测试库被重复使用时先清理
    session.query(SectorMoneyFlow).filter(SectorMoneyFlow.sector_code == "ZZTEST").delete()
    session.query(SectorInfo).filter(SectorInfo.sector_code == "ZZTEST").delete()
    session.commit()
    session.add(SectorInfo(sector_code="ZZTEST", sector_name="测试专用板块", sector_type="concept"))
    session.add(
        SectorMoneyFlow(
            sector_code="ZZTEST",
            record_time=datetime(2026, 12, 1, 10, 30),
            trade_date=datetime(2026, 12, 1),
            main_net_inflow=500000000,
            main_net_ratio=4.0,
        )
    )
    session.commit()
    session.close()
    with TestClient(app) as c:
        yield c


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_list_sectors(client):
    data = client.get("/api/sectors").json()
    assert data["total"] >= 1
    assert data["items"][0]["sector_code"]


def test_sector_money_flow(client):
    data = client.get("/api/sectors/ZZTEST/money-flow").json()
    assert data["main_net_inflow"] == 500000000.0
    assert len(data["windows"]) == 3


def test_ranking_inflow(client):
    data = client.get("/api/sectors/ranking/inflow").json()
    assert data["items"][0]["sector_code"] == "ZZTEST"
    assert data["items"][0]["rank"] == 1


def test_unknown_sector_404(client):
    assert client.get("/api/sectors/NOPE").status_code == 404

"""股票基础信息与个股资金快照。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class StockInfo(Base):
    __tablename__ = "stock_info"
    __table_args__ = (
        UniqueConstraint("stock_code", "market", name="uq_stock_code_market"),
        Index("ix_stock_market", "market"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    stock_code: Mapped[str] = mapped_column(String(16), nullable=False)
    stock_name: Mapped[str] = mapped_column(String(128), nullable=False)
    market: Mapped[str] = mapped_column(String(8), nullable=False)  # SH/SZ/BJ
    secucode: Mapped[str | None] = mapped_column(String(24))  # 000001.SZ
    is_st: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class StockMoneyFlow(Base):
    """个股资金流向快照（对应 stock_money_flow），第二阶段按需采集。"""

    __tablename__ = "stock_money_flow"
    __table_args__ = (
        UniqueConstraint("stock_code", "market", "record_time", name="uq_stock_flow_time"),
        Index("ix_stock_flow_code_time", "stock_code", "record_time"),
        Index("ix_stock_flow_trade_date", "trade_date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    stock_code: Mapped[str] = mapped_column(String(16), nullable=False)
    market: Mapped[str] = mapped_column(String(8), nullable=False)
    record_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    trade_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    main_net_inflow: Mapped[float | None] = mapped_column(Numeric(22, 2))
    main_net_ratio: Mapped[float | None] = mapped_column(Numeric(12, 4))
    super_large_net: Mapped[float | None] = mapped_column(Numeric(22, 2))
    large_net: Mapped[float | None] = mapped_column(Numeric(22, 2))
    source_time: Mapped[datetime | None] = mapped_column(DateTime)
    collected_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="eastmoney")

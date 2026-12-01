"""板块基础信息与行情/资金快照。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SectorInfo(Base):
    __tablename__ = "sector_info"
    __table_args__ = (
        UniqueConstraint("sector_code", "sector_type", name="uq_sector_code_type"),
        Index("ix_sector_type", "sector_type"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    sector_code: Mapped[str] = mapped_column(String(32), nullable=False)
    sector_name: Mapped[str] = mapped_column(String(128), nullable=False)
    sector_type: Mapped[str] = mapped_column(String(16), nullable=False)  # industry/concept/region
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="eastmoney")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class SectorQuote(Base):
    """板块行情快照（对应 sector_quote）。"""

    __tablename__ = "sector_quote"
    __table_args__ = (
        UniqueConstraint("sector_code", "quote_time", name="uq_sector_quote_time"),
        Index("ix_sector_quote_code_time", "sector_code", "quote_time"),
        Index("ix_sector_quote_trade_date", "trade_date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    sector_code: Mapped[str] = mapped_column(String(32), nullable=False)
    quote_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    trade_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    price: Mapped[float | None] = mapped_column(Numeric(18, 4))
    change_pct: Mapped[float | None] = mapped_column(Numeric(12, 4))
    amount: Mapped[float | None] = mapped_column(Numeric(22, 2))
    turnover_rate: Mapped[float | None] = mapped_column(Numeric(12, 4))
    source_time: Mapped[datetime | None] = mapped_column(DateTime)  # 数据源更新时间
    collected_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="eastmoney")


class SectorMoneyFlow(Base):
    """板块资金流向快照（对应 sector_money_flow），金额单位：元。"""

    __tablename__ = "sector_money_flow"
    __table_args__ = (
        UniqueConstraint("sector_code", "record_time", name="uq_sector_flow_time"),
        Index("ix_sector_flow_code_time", "sector_code", "record_time"),
        Index("ix_sector_flow_trade_date", "trade_date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    sector_code: Mapped[str] = mapped_column(String(32), nullable=False)
    record_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    trade_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    main_net_inflow: Mapped[float | None] = mapped_column(Numeric(22, 2))
    main_net_ratio: Mapped[float | None] = mapped_column(Numeric(12, 4))
    super_large_net: Mapped[float | None] = mapped_column(Numeric(22, 2))
    large_net: Mapped[float | None] = mapped_column(Numeric(22, 2))
    medium_net: Mapped[float | None] = mapped_column(Numeric(22, 2))
    small_net: Mapped[float | None] = mapped_column(Numeric(22, 2))
    amount: Mapped[float | None] = mapped_column(Numeric(22, 2))
    source_time: Mapped[datetime | None] = mapped_column(DateTime)
    collected_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="eastmoney")


class CollectRun(Base):
    """采集任务运行记录，用于任务状态与异常追踪（文档 4.7 / 6.3）。"""

    __tablename__ = "collect_run"
    __table_args__ = (Index("ix_collect_run_job_start", "job_name", "started_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_name: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)  # running/success/failed
    started_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    rows_written: Mapped[int] = mapped_column(BigInteger, default=0)
    message: Mapped[str | None] = mapped_column(String(1024))
    error: Mapped[str | None] = mapped_column(String(2048))
    is_market_time: Mapped[bool] = mapped_column(Boolean, default=False)

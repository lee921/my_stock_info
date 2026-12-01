"""定时任务定义与注册（文档 6.3）。

每个任务绑定一个采集器；调度器按建议频率触发。
APScheduler 使用 AsyncIOScheduler，任务为 async。
"""
from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.collectors import (
    ConstituentCollector,
    FocusSectorFlowCollector,
    SectorBasicSyncCollector,
    SectorCollector,
)
from app.core.config import settings
from app.core.logger import get_logger
from app.scheduler.trading_calendar import in_trading_session

log = get_logger(__name__)

_scheduler: AsyncIOScheduler | None = None


async def job_sector_collect() -> None:
    """全部板块行情与资金快照（P0，交易时段内每 30 秒）。"""
    if not in_trading_session():
        return
    await SectorCollector().run()


async def job_sector_basic_sync() -> None:
    """板块基础信息同步（盘前 + 盘后）。"""
    await SectorBasicSyncCollector().run()


async def job_constituent_sync() -> None:
    """成分股全量同步（每日一次）。"""
    await ConstituentCollector().run()


async def job_focus_flow() -> None:
    """重点板块分钟级资金（P1，交易时段内）。"""
    if not in_trading_session():
        return
    await FocusSectorFlowCollector(settings.focus_sector_count).run()


def build_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=settings.timezone)

    # P0 行情/资金：交易时段内高频
    scheduler.add_job(
        job_sector_collect,
        IntervalTrigger(seconds=settings.collect_interval_seconds),
        id="sector_quote_collect",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    # 盘前 08:30、盘后 15:30 同步板块基础信息
    scheduler.add_job(
        job_sector_basic_sync,
        CronTrigger(hour="8,15", minute="30", day_of_week="mon-fri"),
        id="sector_basic_sync",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    # 每日 08:40 同步成分股
    scheduler.add_job(
        job_constituent_sync,
        CronTrigger(hour=settings.constituent_sync_hour, minute="40", day_of_week="mon-fri"),
        id="constituent_sync",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    # 重点板块分钟资金：交易时段每 30 秒
    scheduler.add_job(
        job_focus_flow,
        IntervalTrigger(seconds=max(settings.collect_interval_seconds, 30)),
        id="focus_sector_flow",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    return scheduler


def start_scheduler() -> AsyncIOScheduler | None:
    global _scheduler
    if not settings.scheduler_enabled:
        log.info("scheduler_disabled")
        return None
    if _scheduler is None:
        _scheduler = build_scheduler()
        _scheduler.start()
        log.info("scheduler_started", jobs=len(_scheduler.get_jobs()))
    return _scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        log.info("scheduler_stopped")

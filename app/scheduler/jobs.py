"""定时任务定义与注册（文档 6.3）。

每个任务绑定一个采集器；调度器按建议频率触发。
APScheduler 使用 AsyncIOScheduler，任务为 async。
"""
from __future__ import annotations

from datetime import datetime, timedelta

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
from app.scheduler.trading_calendar import in_trading_session, now_cn

log = get_logger(__name__)

_scheduler: AsyncIOScheduler | None = None


# 数据源最新交易日已发布日内的采集记录，用于避免重复请求日终数据
_last_source_date: dict[str, str] = {}


async def job_sector_collect() -> None:
    """全部板块行情与资金快照（P0）。

    重要：RPT_*_FUNDFLOW 是**日终数据**，一个交易日只更新一次。
    因此策略为：
    - 交易时段内：按间隔探测，但只有数据源日期推进时才全量写入；
      源日期未推进则跳过实际采集，最多每 10 分钟探测一次，避免无谓请求。
    - 非交易时段：收盘后到次日盘前各跑一次，确保当日数据落库。
    """
    now = now_cn()
    today = now.date().isoformat()

    if in_trading_session(now):
        last = _last_source_date.get("date")
        if last == today:
            return  # 今日数据已入库，不再重复采集
        # 限流：交易时段每 10 分钟才探测一次
        last_probe = _last_source_date.get("probe")
        if last_probe and (now - datetime.fromisoformat(last_probe)).total_seconds() < 600:
            return
        _last_source_date["probe"] = now.isoformat()

    result = await SectorCollector().run()
    if result.get("status") == "success" and not result.get("is_stale_source"):
        _last_source_date["date"] = today
        log.info("sector_data_updated", trade_date=result.get("source_trade_date"))


async def job_sector_collect_close() -> None:
    """收盘后采集当日最终数据。"""
    await SectorCollector().run()


async def job_sector_basic_sync() -> None:
    """板块基础信息同步（盘前 + 盘后）。"""
    await SectorBasicSyncCollector().run()


async def job_constituent_sync() -> None:
    """成分股全量同步（每日一次）。

    必须全量：只有重新抓取才能发现成分股的新增与移除。
    """
    await ConstituentCollector(skip_synced=False).run()


# 分钟资金接口连续失败后的退避：避免每 30 秒对已被封锁的接口狂刷
_MINUTE_FLOW_BACKOFF_SECONDS = 1800
_minute_flow_blocked_until: dict[str, datetime] = {}


async def job_focus_flow() -> None:
    """重点板块分钟级资金（P1，交易时段内）。

    push2his 的 fflow 接口在部分网络被拦。若上一轮全部失败，
    退避 30 分钟再试，避免无意义的高频请求与超时堆积。
    """
    now = now_cn()
    if not in_trading_session(now):
        return
    blocked_until = _minute_flow_blocked_until.get("until")
    if blocked_until and now < blocked_until:
        return

    result = await FocusSectorFlowCollector(settings.focus_sector_count).run()
    if result.get("status") == "success" and result.get("sectors_ok", 0) == 0:
        _minute_flow_blocked_until["until"] = now + timedelta(seconds=_MINUTE_FLOW_BACKOFF_SECONDS)
        log.info("minute_flow_backoff", seconds=_MINUTE_FLOW_BACKOFF_SECONDS)
    else:
        _minute_flow_blocked_until.pop("until", None)


def build_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=settings.timezone)

    # P0 行情/资金：交易时段内定期探测（源日期未推进则跳过）
    scheduler.add_job(
        job_sector_collect,
        IntervalTrigger(seconds=settings.collect_interval_seconds),
        id="sector_quote_collect",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    # 收盘后 15:10 采当日最终数据（日终数据此时已更新）
    scheduler.add_job(
        job_sector_collect_close,
        CronTrigger(hour=15, minute=10, day_of_week="mon-fri"),
        id="sector_collect_close",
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

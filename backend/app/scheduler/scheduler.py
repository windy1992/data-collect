import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.config import settings
from app.core import mq
from app.db.database import SessionLocal
from app.db.models import Pipeline, Task

logger = logging.getLogger("scheduler")

_scheduler: AsyncIOScheduler | None = None


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")
    return _scheduler


def _build_trigger(schedule_type: str, schedule_expr: str):
    if schedule_type == "cron":
        return CronTrigger.from_crontab(schedule_expr)
    # interval: 秒数
    return IntervalTrigger(seconds=int(schedule_expr))


async def dispatch_pipeline(
    pipeline_id: int,
    *,
    request_override: dict | None = None,
    parent_task_id: int | None = None,
) -> int:
    """创建一条任务并投递到爬取队列, 返回 task_id。

    request_override: 本次执行覆盖 pipeline.request 的请求上下文。
    parent_task_id: 由 parser spawn 出的子任务来源。
    """
    db = SessionLocal()
    try:
        pipeline = db.get(Pipeline, pipeline_id)
        if pipeline is None:
            logger.warning("pipeline %s 不存在, 跳过调度", pipeline_id)
            return -1
        task = Task(
            pipeline_id=pipeline_id,
            status="pending",
            stage="crawl",
            payload={},
            request=request_override or {},
            parent_task_id=parent_task_id,
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        task_id = task.id
    finally:
        db.close()

    await mq.publish(
        settings.crawl_queue,
        {"task_id": task_id, "pipeline_id": pipeline_id, "stage": "crawl", "data": {}},
    )
    logger.info("pipeline %s 调度产生任务 %s", pipeline_id, task_id)
    return task_id


def add_pipeline_job(pipeline: Pipeline) -> None:
    scheduler = get_scheduler()
    job_id = f"pipeline:{pipeline.id}"
    scheduler.add_job(
        dispatch_pipeline,
        trigger=_build_trigger(pipeline.schedule_type, pipeline.schedule_expr),
        args=[pipeline.id],
        id=job_id,
        replace_existing=True,
    )
    logger.info("已注册调度 %s (%s=%s)", job_id, pipeline.schedule_type, pipeline.schedule_expr)


def remove_pipeline_job(pipeline_id: int) -> None:
    scheduler = get_scheduler()
    job_id = f"pipeline:{pipeline_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
        logger.info("已移除调度 %s", job_id)


def reload_jobs() -> None:
    """从数据库加载所有 enabled 的 pipeline 注册调度。"""
    db = SessionLocal()
    try:
        pipelines = db.query(Pipeline).filter(Pipeline.enabled.is_(True)).all()
    finally:
        db.close()
    for p in pipelines:
        add_pipeline_job(p)


def start_scheduler() -> None:
    scheduler = get_scheduler()
    if not scheduler.running:
        scheduler.start()
        reload_jobs()
        logger.info("调度器已启动")


def shutdown_scheduler() -> None:
    scheduler = get_scheduler()
    if scheduler.running:
        scheduler.shutdown(wait=False)

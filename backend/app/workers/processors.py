import asyncio
import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.config import settings
from app.core import mq
from app.core.request_ctx import merge_request
from app.db.database import SessionLocal
from app.db.models import Pipeline, Task
from app.scheduler.scheduler import dispatch_pipeline
from app.workers.factory import build_crawler, build_parser, build_sinker

logger = logging.getLogger("worker")


def _update_task(task_id: int, **fields: Any) -> None:
    db = SessionLocal()
    try:
        task = db.get(Task, task_id)
        if task is None:
            return
        for k, v in fields.items():
            setattr(task, k, v)
        db.commit()
    finally:
        db.close()


def _mark_failed(task_id: int, stage: str, payload: dict[str, Any], error: str) -> None:
    _update_task(task_id, status="failed", stage=stage, payload=payload, error=error)
    logger.error("任务 %s 在 %s 阶段失败: %s", task_id, stage, error)


def _load_pipeline(pipeline_id: int) -> Pipeline | None:
    db = SessionLocal()
    try:
        stmt = (
            select(Pipeline)
            .options(
                selectinload(Pipeline.crawler),
                selectinload(Pipeline.parser),
                selectinload(Pipeline.sinker),
            )
            .where(Pipeline.id == pipeline_id)
        )
        return db.execute(stmt).scalar_one_or_none()
    finally:
        db.close()


def _load_task_request(task_id: int) -> dict[str, Any]:
    db = SessionLocal()
    try:
        task = db.get(Task, task_id)
        return (task.request or {}) if task else {}
    finally:
        db.close()


async def handle_crawl(msg: dict[str, Any]) -> None:
    task_id = msg["task_id"]
    pipeline_id = msg["pipeline_id"]
    pipeline = await asyncio.to_thread(_load_pipeline, pipeline_id)
    if pipeline is None:
        _mark_failed(task_id, "crawl", {}, f"pipeline {pipeline_id} 不存在")
        return

    await asyncio.to_thread(_update_task, task_id, status="crawling", stage="crawl")
    try:
        task_request = await asyncio.to_thread(_load_task_request, task_id)
        request_ctx = merge_request(
            pipeline.crawler.config or {},
            pipeline.url,
            pipeline.request or {},
            task_request,
        )
        crawler = build_crawler(pipeline.crawler)
        result = await crawler.fetch(request_ctx["url"], request_ctx)
        raw = result.to_dict()
        await mq.publish(
            settings.parse_queue,
            {"task_id": task_id, "pipeline_id": pipeline_id, "stage": "parse", "data": raw},
        )
    except Exception as exc:  # noqa: BLE001
        _mark_failed(task_id, "crawl", {}, str(exc))


async def handle_parse(msg: dict[str, Any]) -> None:
    task_id = msg["task_id"]
    pipeline_id = msg["pipeline_id"]
    raw: dict[str, Any] = msg.get("data", {})
    pipeline = await asyncio.to_thread(_load_pipeline, pipeline_id)
    if pipeline is None:
        _mark_failed(task_id, "parse", raw, f"pipeline {pipeline_id} 不存在")
        return

    await asyncio.to_thread(_update_task, task_id, status="parsing", stage="parse")
    try:
        parser = build_parser(pipeline.parser)
        parse_result = await asyncio.to_thread(parser.parse, raw)
        await mq.publish(
            settings.sink_queue,
            {
                "task_id": task_id,
                "pipeline_id": pipeline_id,
                "stage": "sink",
                "data": parse_result.records,
            },
        )
        for spec in parse_result.spawn_tasks:
            child_id = await dispatch_pipeline(
                spec.pipeline_id,
                request_override=spec.request,
                parent_task_id=task_id,
            )
            logger.info("任务 %s 派生子任务 %s (pipeline %s)", task_id, child_id, spec.pipeline_id)
    except Exception as exc:  # noqa: BLE001
        _mark_failed(task_id, "parse", raw, str(exc))


async def handle_sink(msg: dict[str, Any]) -> None:
    task_id = msg["task_id"]
    pipeline_id = msg["pipeline_id"]
    records: list[dict[str, Any]] = msg.get("data", [])
    pipeline = await asyncio.to_thread(_load_pipeline, pipeline_id)
    if pipeline is None:
        _mark_failed(task_id, "sink", {"records": records}, f"pipeline {pipeline_id} 不存在")
        return

    await asyncio.to_thread(_update_task, task_id, status="sinking", stage="sink")
    try:
        sinker = build_sinker(pipeline.sinker)
        count = await asyncio.to_thread(sinker.sink, records)
        _update_task(
            task_id,
            status="success",
            stage="sink",
            payload={"sunk": count},
            error=None,
        )
        logger.info("任务 %s 完成, 入库 %s 条", task_id, count)
    except Exception as exc:  # noqa: BLE001
        _mark_failed(task_id, "sink", {"records": records}, str(exc))

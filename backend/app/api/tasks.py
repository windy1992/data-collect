from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import settings
from app.core import mq
from app.db.database import get_db
from app.db.models import Pipeline, Task
from app.schemas.schemas import MessageOut, TaskCreateBody, TaskOut
from app.scheduler import scheduler as sched

router = APIRouter(prefix="/tasks", tags=["tasks"])

_STAGE_QUEUE = {
    "crawl": settings.crawl_queue,
    "parse": settings.parse_queue,
    "sink": settings.sink_queue,
}


@router.get("", response_model=list[TaskOut])
def list_tasks(
    pipeline_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(Task)
    if pipeline_id is not None:
        q = q.filter(Task.pipeline_id == pipeline_id)
    if status is not None:
        q = q.filter(Task.status == status)
    return q.order_by(Task.id.desc()).offset(offset).limit(limit).all()


@router.post("", response_model=MessageOut)
async def create_task(body: TaskCreateBody, db: Session = Depends(get_db)):
    if db.get(Pipeline, body.pipeline_id) is None:
        raise HTTPException(400, "pipeline 不存在")
    if body.parent_task_id is not None and db.get(Task, body.parent_task_id) is None:
        raise HTTPException(400, "parent_task 不存在")
    task_id = await sched.dispatch_pipeline(
        body.pipeline_id,
        request_override=body.request,
        parent_task_id=body.parent_task_id,
    )
    return MessageOut(message=f"已触发, task_id={task_id}")


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db)):
    obj = db.get(Task, task_id)
    if obj is None:
        raise HTTPException(404, "task 不存在")
    return obj


@router.post("/{task_id}/retry", response_model=MessageOut)
async def retry_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, "task 不存在")
    if task.status != "failed":
        raise HTTPException(400, "仅失败任务可重试")

    stage = task.stage
    queue = _STAGE_QUEUE.get(stage)
    if queue is None:
        raise HTTPException(400, f"未知 stage: {stage}")

    if stage == "crawl":
        data = {}
    elif stage == "parse":
        data = task.payload or {}
    else:  # sink
        data = (task.payload or {}).get("records", [])

    task.status = "pending"
    task.error = None
    task.retry_count = (task.retry_count or 0) + 1
    db.commit()

    await mq.publish(
        queue,
        {
            "task_id": task.id,
            "pipeline_id": task.pipeline_id,
            "stage": stage,
            "data": data,
        },
    )
    return MessageOut(message=f"已重新投递到 {queue}")

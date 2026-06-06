from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Crawler, Parser, Pipeline, Sinker
from app.schemas.schemas import (
    MessageOut,
    PipelineCreate,
    PipelineOut,
    PipelineRunBody,
    PipelineUpdate,
)
from app.scheduler import scheduler as sched

router = APIRouter(prefix="/pipelines", tags=["pipelines"])


def _validate_refs(db: Session, crawler_id: int, parser_id: int, sinker_id: int) -> None:
    if db.get(Crawler, crawler_id) is None:
        raise HTTPException(400, "crawler 不存在")
    if db.get(Parser, parser_id) is None:
        raise HTTPException(400, "parser 不存在")
    if db.get(Sinker, sinker_id) is None:
        raise HTTPException(400, "sinker 不存在")


def _sync_job(db: Session, pipeline: Pipeline) -> None:
    if pipeline.enabled:
        sched.add_pipeline_job(pipeline)
    else:
        sched.remove_pipeline_job(pipeline.id)


@router.get("", response_model=list[PipelineOut])
def list_pipelines(db: Session = Depends(get_db)):
    return db.query(Pipeline).order_by(Pipeline.id.desc()).all()


@router.post("", response_model=PipelineOut)
def create_pipeline(body: PipelineCreate, db: Session = Depends(get_db)):
    _validate_refs(db, body.crawler_id, body.parser_id, body.sinker_id)
    obj = Pipeline(**body.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    _sync_job(db, obj)
    return obj


@router.get("/{pipeline_id}", response_model=PipelineOut)
def get_pipeline(pipeline_id: int, db: Session = Depends(get_db)):
    obj = db.get(Pipeline, pipeline_id)
    if obj is None:
        raise HTTPException(404, "pipeline 不存在")
    return obj


@router.put("/{pipeline_id}", response_model=PipelineOut)
def update_pipeline(pipeline_id: int, body: PipelineUpdate, db: Session = Depends(get_db)):
    obj = db.get(Pipeline, pipeline_id)
    if obj is None:
        raise HTTPException(404, "pipeline 不存在")
    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(obj, k, v)
    _validate_refs(db, obj.crawler_id, obj.parser_id, obj.sinker_id)
    db.commit()
    db.refresh(obj)
    _sync_job(db, obj)
    return obj


@router.delete("/{pipeline_id}", response_model=MessageOut)
def delete_pipeline(pipeline_id: int, db: Session = Depends(get_db)):
    obj = db.get(Pipeline, pipeline_id)
    if obj is None:
        raise HTTPException(404, "pipeline 不存在")
    sched.remove_pipeline_job(pipeline_id)
    db.delete(obj)
    db.commit()
    return MessageOut(message="deleted")


@router.post("/{pipeline_id}/enable", response_model=PipelineOut)
def enable_pipeline(pipeline_id: int, db: Session = Depends(get_db)):
    obj = db.get(Pipeline, pipeline_id)
    if obj is None:
        raise HTTPException(404, "pipeline 不存在")
    obj.enabled = True
    db.commit()
    db.refresh(obj)
    sched.add_pipeline_job(obj)
    return obj


@router.post("/{pipeline_id}/disable", response_model=PipelineOut)
def disable_pipeline(pipeline_id: int, db: Session = Depends(get_db)):
    obj = db.get(Pipeline, pipeline_id)
    if obj is None:
        raise HTTPException(404, "pipeline 不存在")
    obj.enabled = False
    db.commit()
    db.refresh(obj)
    sched.remove_pipeline_job(pipeline_id)
    return obj


@router.post("/{pipeline_id}/run", response_model=MessageOut)
async def run_pipeline(
    pipeline_id: int,
    body: PipelineRunBody | None = None,
    db: Session = Depends(get_db),
):
    obj = db.get(Pipeline, pipeline_id)
    if obj is None:
        raise HTTPException(404, "pipeline 不存在")
    request_override = body.request if body else None
    task_id = await sched.dispatch_pipeline(pipeline_id, request_override=request_override)
    return MessageOut(message=f"已触发, task_id={task_id}")

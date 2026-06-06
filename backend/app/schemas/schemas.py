from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Crawler ----------
class CrawlerBase(BaseModel):
    name: str
    type: str = "http"
    config: dict[str, Any] = Field(default_factory=dict)


class CrawlerCreate(CrawlerBase):
    pass


class CrawlerUpdate(BaseModel):
    name: str | None = None
    type: str | None = None
    config: dict[str, Any] | None = None


class CrawlerOut(CrawlerBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


# ---------- Parser ----------
class ParserBase(BaseModel):
    name: str
    type: str
    rules: dict[str, Any] = Field(default_factory=dict)
    script: str | None = None


class ParserCreate(ParserBase):
    pass


class ParserUpdate(BaseModel):
    name: str | None = None
    type: str | None = None
    rules: dict[str, Any] | None = None
    script: str | None = None


class ParserOut(ParserBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


# ---------- Sinker ----------
class SinkerBase(BaseModel):
    name: str
    type: str
    conn_config: dict[str, Any] = Field(default_factory=dict)
    target: str
    field_map: dict[str, Any] = Field(default_factory=dict)

    @field_validator("name", "target")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()


class SinkerCreate(SinkerBase):
    pass


class SinkerUpdate(BaseModel):
    name: str | None = None
    type: str | None = None
    conn_config: dict[str, Any] | None = None
    target: str | None = None
    field_map: dict[str, Any] | None = None


class SinkerOut(SinkerBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


# ---------- Request 上下文 ----------
class RequestContext(BaseModel):
    """业务请求上下文, 用于 Pipeline.request / Task.request 覆盖。"""

    url: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    body: Any = None
    body_type: str = "json"
    headers: dict[str, Any] = Field(default_factory=dict)


# ---------- Pipeline ----------
class PipelineBase(BaseModel):
    name: str
    url: str
    request: dict[str, Any] = Field(default_factory=dict)
    crawler_id: int
    parser_id: int
    sinker_id: int
    schedule_type: str = "interval"
    schedule_expr: str = "3600"
    enabled: bool = False


class PipelineCreate(PipelineBase):
    pass


class PipelineUpdate(BaseModel):
    name: str | None = None
    url: str | None = None
    request: dict[str, Any] | None = None
    crawler_id: int | None = None
    parser_id: int | None = None
    sinker_id: int | None = None
    schedule_type: str | None = None
    schedule_expr: str | None = None
    enabled: bool | None = None


class PipelineOut(PipelineBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


class PipelineRunBody(BaseModel):
    """POST /pipelines/{id}/run 的可选请求覆盖。"""

    request: dict[str, Any] = Field(default_factory=dict)


# ---------- Task ----------
class TaskCreateBody(BaseModel):
    pipeline_id: int
    request: dict[str, Any] = Field(default_factory=dict)
    parent_task_id: int | None = None


class TaskOut(ORMModel):
    id: int
    pipeline_id: int
    status: str
    stage: str
    payload: dict[str, Any]
    request: dict[str, Any]
    parent_task_id: int | None
    error: str | None
    retry_count: int
    created_at: datetime
    updated_at: datetime


# ---------- Misc ----------
class TypeInfo(BaseModel):
    crawler: list[str]
    parser: list[str]
    sinker: list[str]


class MessageOut(BaseModel):
    message: str

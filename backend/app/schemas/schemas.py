from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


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


# ---------- Pipeline ----------
class PipelineBase(BaseModel):
    name: str
    url: str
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


# ---------- Task ----------
class TaskOut(ORMModel):
    id: int
    pipeline_id: int
    status: str
    stage: str
    payload: dict[str, Any]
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

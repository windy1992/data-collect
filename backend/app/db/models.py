from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class Crawler(Base, TimestampMixin):
    __tablename__ = "crawlers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False, default="http")
    # config: 传输层默认值 (method / headers / timeout / encoding)
    config: Mapped[dict] = mapped_column(JSON, default=dict)


class Parser(Base, TimestampMixin):
    __tablename__ = "parsers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    # type: html / xml / json / script
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    # rules: 字段映射配置
    rules: Mapped[dict] = mapped_column(JSON, default=dict)
    # 自定义脚本 (type=script 时使用)
    script: Mapped[str | None] = mapped_column(Text, nullable=True)


class Sinker(Base, TimestampMixin):
    __tablename__ = "sinkers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    # type: mysql / es
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    # conn_config: 连接信息
    conn_config: Mapped[dict] = mapped_column(JSON, default=dict)
    # target: 表名 / index 名
    target: Mapped[str] = mapped_column(String(128), nullable=False)
    # field_map: 记录字段 -> 目标列 的映射 (空则原样写入)
    field_map: Mapped[dict] = mapped_column(JSON, default=dict)


class Pipeline(Base, TimestampMixin):
    __tablename__ = "pipelines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    # request: 业务请求上下文 (params / body / body_type / headers), 覆盖 crawler 默认
    request: Mapped[dict] = mapped_column(JSON, default=dict)
    crawler_id: Mapped[int] = mapped_column(ForeignKey("crawlers.id"), nullable=False)
    parser_id: Mapped[int] = mapped_column(ForeignKey("parsers.id"), nullable=False)
    sinker_id: Mapped[int] = mapped_column(ForeignKey("sinkers.id"), nullable=False)
    # schedule_type: cron / interval
    schedule_type: Mapped[str] = mapped_column(String(16), default="interval")
    # schedule_expr: interval=秒数; cron="* * * * *"
    schedule_expr: Mapped[str] = mapped_column(String(128), default="3600")
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)

    crawler: Mapped[Crawler] = relationship()
    parser: Mapped[Parser] = relationship()
    sinker: Mapped[Sinker] = relationship()


class Task(Base, TimestampMixin):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pipeline_id: Mapped[int] = mapped_column(ForeignKey("pipelines.id"), nullable=False)
    # status: pending / crawling / parsing / sinking / success / failed
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    # stage: crawl / parse / sink (当前/失败所处阶段)
    stage: Mapped[str] = mapped_column(String(16), default="crawl")
    # payload: 阶段间流转的数据
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    # request: 本次执行的请求覆盖, 优先级高于 pipeline.request
    request: Mapped[dict] = mapped_column(JSON, default=dict)
    # parent_task_id: 由 parser spawn 出的子任务追溯来源
    parent_task_id: Mapped[int | None] = mapped_column(
        ForeignKey("tasks.id"), nullable=True
    )
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

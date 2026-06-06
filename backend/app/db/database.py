import logging
from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

logger = logging.getLogger("db")

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=3600,
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# 已有表缺失时需补齐的新增列 (开发环境轻量迁移)。
_COLUMN_PATCHES: dict[str, dict[str, str]] = {
    "pipelines": {
        "request": "JSON",
    },
    "tasks": {
        "request": "JSON",
        "parent_task_id": "INTEGER",
    },
}


def _patch_columns() -> None:
    """为已存在的表补充新增列, 避免必须重建数据库卷。"""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    with engine.begin() as conn:
        for table, columns in _COLUMN_PATCHES.items():
            if table not in existing_tables:
                continue
            present = {c["name"] for c in inspector.get_columns(table)}
            for name, ddl_type in columns.items():
                if name in present:
                    continue
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl_type}"))
                logger.info("已为表 %s 补充列 %s", table, name)


def init_db() -> None:
    """开发环境下直接建表 (生产请使用 Alembic 迁移)。"""
    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _patch_columns()

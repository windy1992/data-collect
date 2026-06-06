from typing import Any

from sqlalchemy import create_engine, text

from app.core.registry import sinker_registry
from app.sinker.base import BaseSinker


@sinker_registry.register("mysql")
class MysqlSinker(BaseSinker):
    """写入 MySQL 指定表。

    conn_config: host / port / user / password / database
    target: 表名
    field_map: {记录字段: 表列} (空则用记录原始字段)
    """

    def _engine(self):
        c = self.conn_config
        url = (
            f"mysql+pymysql://{c.get('user', 'root')}:{c.get('password', '')}"
            f"@{c.get('host', 'localhost')}:{c.get('port', 3306)}"
            f"/{c['database']}?charset=utf8mb4"
        )
        return create_engine(url, pool_pre_ping=True, future=True)

    def sink(self, records: list[dict[str, Any]]) -> int:
        if not records:
            return 0

        table = self.target.strip()
        mapped = [self.map_record(r) for r in records]
        columns = list(mapped[0].keys())
        col_clause = ", ".join(f"`{c}`" for c in columns)
        val_clause = ", ".join(f":{c}" for c in columns)
        update_clause = ", ".join(f"`{c}`=VALUES(`{c}`)" for c in columns)
        sql = (
            f"INSERT INTO `{table}` ({col_clause}) VALUES ({val_clause}) "
            f"ON DUPLICATE KEY UPDATE {update_clause}"
        )

        engine = self._engine()
        try:
            with engine.begin() as conn:
                conn.execute(text(sql), mapped)
        finally:
            engine.dispose()
        return len(mapped)

from abc import ABC, abstractmethod
from typing import Any


class BaseSinker(ABC):
    """入库器基类。

    conn_config: 连接信息
    target: 目标表 / index
    field_map: {记录字段: 目标列} (为空则原样写入)
    """

    def __init__(
        self,
        conn_config: dict[str, Any] | None = None,
        target: str = "",
        field_map: dict[str, str] | None = None,
    ) -> None:
        self.conn_config = conn_config or {}
        self.target = target
        self.field_map = field_map or {}

    def map_record(self, record: dict[str, Any]) -> dict[str, Any]:
        if not self.field_map:
            return record
        return {dst: record.get(src) for src, dst in self.field_map.items()}

    @abstractmethod
    def sink(self, records: list[dict[str, Any]]) -> int:
        """写入记录, 返回写入条数。"""
        ...

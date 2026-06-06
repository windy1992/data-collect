from abc import ABC, abstractmethod
from typing import Any

from app.parser.result import ParseResult


class BaseParser(ABC):
    """解析器基类。

    rules / script 来自 Parser 配置, raw 为 crawler 的 RawResult.to_dict()。
    parse 返回 ParseResult: 入库记录 + 可选的派生子任务 (spawn_tasks)。
    """

    def __init__(self, rules: dict[str, Any] | None = None, script: str | None = None) -> None:
        self.rules = rules or {}
        self.script = script

    @abstractmethod
    def parse(self, raw: dict[str, Any]) -> ParseResult:
        ...

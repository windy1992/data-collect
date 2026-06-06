from abc import ABC, abstractmethod
from typing import Any


class BaseParser(ABC):
    """解析器基类。

    rules / script 来自 Parser 配置, raw 为 crawler 的 RawResult.to_dict()。
    parse 返回结构化记录列表 list[dict]。
    """

    def __init__(self, rules: dict[str, Any] | None = None, script: str | None = None) -> None:
        self.rules = rules or {}
        self.script = script

    @abstractmethod
    def parse(self, raw: dict[str, Any]) -> list[dict[str, Any]]:
        ...

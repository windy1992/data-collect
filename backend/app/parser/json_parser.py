import json
from typing import Any

from jsonpath_ng.ext import parse as jsonpath_parse

from app.core.registry import parser_registry
from app.parser.base import BaseParser


@parser_registry.register("json")
class JsonParser(BaseParser):
    """JSON 解析, 基于 jsonpath 提取。

    rules:
        row_selector: 列表 jsonpath (可选, 提供则对每个元素提取字段)
        fields: {字段名: jsonpath 表达式 (相对 row 或根)}
    """

    @staticmethod
    def _first(expr: str, data: Any) -> Any:
        matches = jsonpath_parse(expr).find(data)
        if not matches:
            return None
        if len(matches) == 1:
            return matches[0].value
        return [m.value for m in matches]

    def parse(self, raw: dict[str, Any]) -> list[dict[str, Any]]:
        content = raw.get("content", "")
        data = json.loads(content) if isinstance(content, str) else content
        fields: dict[str, str] = self.rules.get("fields", {})

        row_selector: str | None = self.rules.get("row_selector")
        if row_selector:
            rows = jsonpath_parse(row_selector).find(data)
            records = []
            for r in rows:
                records.append(
                    {name: self._first(expr, r.value) for name, expr in fields.items()}
                )
            return records

        return [{name: self._first(expr, data) for name, expr in fields.items()}]

from typing import Any

from parsel import Selector

from app.core.registry import parser_registry
from app.parser.base import BaseParser
from app.parser.result import ParseResult, build_spawn_tasks


@parser_registry.register("xml")
class XmlParser(BaseParser):
    """XML 解析, 基于 xpath 提取。

    rules:
        row_selector: 列表节点 xpath (可选)
        fields: {字段名: {selector: xpath, attr: text|属性名, multiple: bool}}
        spawn: {pipeline_id, url_field?, request?} (可选, 为每条记录派生子任务)
    """

    def _extract(self, sel: Selector, field_cfg: dict[str, Any]) -> Any:
        expr: str = field_cfg.get("selector", "")
        attr: str = field_cfg.get("attr", "text")
        multiple: bool = bool(field_cfg.get("multiple", False))

        nodes = sel.xpath(expr)
        if attr == "text":
            values = [v.strip() for v in nodes.xpath("string(.)").getall()]
        else:
            values = nodes.xpath(f"@{attr}").getall()

        if multiple:
            return values
        return values[0] if values else None

    def parse(self, raw: dict[str, Any]) -> ParseResult:
        content: str = raw.get("content", "")
        root = Selector(text=content, type="xml")
        fields: dict[str, Any] = self.rules.get("fields", {})

        row_selector: str | None = self.rules.get("row_selector")
        if row_selector:
            rows = root.xpath(row_selector)
            records = [
                {name: self._extract(row, cfg) for name, cfg in fields.items()} for row in rows
            ]
        else:
            records = [{name: self._extract(root, cfg) for name, cfg in fields.items()}]

        spawn_tasks = build_spawn_tasks(records, self.rules.get("spawn"))
        return ParseResult(records=records, spawn_tasks=spawn_tasks)

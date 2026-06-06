from typing import Any

from parsel import Selector

from app.core.registry import parser_registry
from app.parser.base import BaseParser
from app.parser.result import ParseResult, build_spawn_tasks


def _extract(sel: Selector, field_cfg: dict[str, Any]) -> Any:
    """根据单个字段配置从 selector 提取值。

    field_cfg:
        selector: css / xpath 表达式
        type: css | xpath (默认 css)
        attr: text(默认) | html | 具体属性名
        multiple: 是否返回列表
    """
    expr: str = field_cfg.get("selector", "")
    stype: str = field_cfg.get("type", "css")
    attr: str = field_cfg.get("attr", "text")
    multiple: bool = bool(field_cfg.get("multiple", False))

    nodes = sel.xpath(expr) if stype == "xpath" else sel.css(expr)

    if attr == "text":
        values = nodes.xpath("string(.)").getall() if stype == "xpath" else [
            "".join(n.css("::text").getall()) for n in nodes
        ]
        values = [v.strip() for v in values]
    elif attr == "html":
        values = nodes.getall()
    else:
        values = nodes.xpath(f"@{attr}").getall()

    if multiple:
        return values
    return values[0] if values else None


@parser_registry.register("html")
class HtmlParser(BaseParser):
    """HTML 解析, 支持 css / xpath 字段提取。

    rules:
        row_selector: 列表项选择器 (可选, 提供则逐项提取多条记录)
        row_type: css | xpath
        fields: {字段名: field_cfg}
        spawn: {pipeline_id, url_field?, request?} (可选, 为每条记录派生子任务)
    """

    def parse(self, raw: dict[str, Any]) -> ParseResult:
        content: str = raw.get("content", "")
        root = Selector(text=content)
        fields: dict[str, Any] = self.rules.get("fields", {})

        row_selector: str | None = self.rules.get("row_selector")
        if row_selector:
            row_type: str = self.rules.get("row_type", "css")
            rows = root.xpath(row_selector) if row_type == "xpath" else root.css(row_selector)
            records = [
                {name: _extract(row, cfg) for name, cfg in fields.items()} for row in rows
            ]
        else:
            records = [{name: _extract(root, cfg) for name, cfg in fields.items()}]

        spawn_tasks = build_spawn_tasks(records, self.rules.get("spawn"))
        return ParseResult(records=records, spawn_tasks=spawn_tasks)

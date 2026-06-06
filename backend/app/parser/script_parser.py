import json
import re
from typing import Any

from app.core.registry import parser_registry
from app.parser.base import BaseParser

# 受限内置函数, 避免脚本访问危险操作 (open / import / eval 等)。
_SAFE_BUILTINS = {
    "len": len,
    "range": range,
    "enumerate": enumerate,
    "str": str,
    "int": int,
    "float": float,
    "bool": bool,
    "list": list,
    "dict": dict,
    "set": set,
    "tuple": tuple,
    "sorted": sorted,
    "sum": sum,
    "min": min,
    "max": max,
    "abs": abs,
    "round": round,
    "zip": zip,
    "map": map,
    "filter": filter,
    "any": any,
    "all": all,
    "print": print,
}


@parser_registry.register("script")
class ScriptParser(BaseParser):
    """自定义脚本解析。

    脚本在受限命名空间执行, 可用变量:
        raw: 爬取结果 dict (含 content / status_code / headers / url)
        json, re: 标准库模块
    脚本须将结果列表赋值给 result, 例如:
        data = json.loads(raw["content"])
        result = [{"title": item["t"]} for item in data["list"]]
    """

    def parse(self, raw: dict[str, Any]) -> list[dict[str, Any]]:
        if not self.script:
            return []

        sandbox_globals: dict[str, Any] = {
            "__builtins__": _SAFE_BUILTINS,
            "json": json,
            "re": re,
        }
        sandbox_locals: dict[str, Any] = {"raw": raw, "result": []}

        exec(self.script, sandbox_globals, sandbox_locals)  # noqa: S102

        result = sandbox_locals.get("result", [])
        if isinstance(result, dict):
            return [result]
        if not isinstance(result, list):
            raise ValueError("脚本必须将 result 设为 list 或 dict")
        return result

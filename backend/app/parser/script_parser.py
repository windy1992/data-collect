import json
import re
from typing import Any

from app.core.registry import parser_registry
from app.parser.base import BaseParser
from app.parser.result import ParseResult, SpawnTaskSpec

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
    脚本须将入库记录列表赋值给 result, 例如:
        data = json.loads(raw["content"])
        result = [{"title": item["t"]} for item in data["list"]]
    可选: 将派生子任务赋值给 spawn_tasks, 用于触发其它 pipeline:
        spawn_tasks = [{"pipeline_id": 2, "request": {"url": r["detail_url"]}} for r in result]
    """

    def parse(self, raw: dict[str, Any]) -> ParseResult:
        if not self.script:
            return ParseResult(records=[])

        sandbox_globals: dict[str, Any] = {
            "__builtins__": _SAFE_BUILTINS,
            "json": json,
            "re": re,
        }
        sandbox_locals: dict[str, Any] = {"raw": raw, "result": [], "spawn_tasks": []}

        exec(self.script, sandbox_globals, sandbox_locals)  # noqa: S102

        result = sandbox_locals.get("result", [])
        if isinstance(result, dict):
            records = [result]
        elif isinstance(result, list):
            records = result
        else:
            raise ValueError("脚本必须将 result 设为 list 或 dict")

        spawn_tasks = self._parse_spawn(sandbox_locals.get("spawn_tasks", []))
        return ParseResult(records=records, spawn_tasks=spawn_tasks)

    @staticmethod
    def _parse_spawn(raw_spawn: Any) -> list[SpawnTaskSpec]:
        if not raw_spawn:
            return []
        if not isinstance(raw_spawn, list):
            raise ValueError("spawn_tasks 必须为 list")
        tasks: list[SpawnTaskSpec] = []
        for item in raw_spawn:
            if not isinstance(item, dict) or "pipeline_id" not in item:
                raise ValueError("spawn_tasks 每项须含 pipeline_id")
            tasks.append(
                SpawnTaskSpec(
                    pipeline_id=int(item["pipeline_id"]),
                    request=item.get("request") or {},
                )
            )
        return tasks

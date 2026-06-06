from dataclasses import dataclass, field
from typing import Any


@dataclass
class SpawnTaskSpec:
    """解析阶段派生的子任务: 绑定到目标 pipeline, 可附带请求覆盖。"""

    pipeline_id: int
    request: dict[str, Any] = field(default_factory=dict)


@dataclass
class ParseResult:
    """解析结果: 入库记录 + 可选的派生子任务。"""

    records: list[dict[str, Any]]
    spawn_tasks: list[SpawnTaskSpec] = field(default_factory=list)


def build_spawn_tasks(
    records: list[dict[str, Any]], spawn: dict[str, Any] | None
) -> list[SpawnTaskSpec]:
    """根据声明式 spawn 配置, 从记录列表生成子任务。

    spawn:
        pipeline_id: 目标 pipeline (必填)
        url_field: 取记录中该字段作为子任务请求 url (可选)
        request: 附加到每个子任务的固定请求覆盖 (可选)
    """
    if not spawn:
        return []
    pipeline_id = spawn.get("pipeline_id")
    if pipeline_id is None:
        return []

    url_field: str | None = spawn.get("url_field")
    base_request: dict[str, Any] = spawn.get("request") or {}

    tasks: list[SpawnTaskSpec] = []
    for record in records:
        request = dict(base_request)
        if url_field and record.get(url_field):
            request["url"] = record[url_field]
        tasks.append(SpawnTaskSpec(pipeline_id=pipeline_id, request=request))
    return tasks

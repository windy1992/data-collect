from typing import Any


def _merge_dict(base: dict[str, Any] | None, override: dict[str, Any] | None) -> dict[str, Any]:
    merged = dict(base or {})
    merged.update(override or {})
    return merged


def merge_request(
    crawler_config: dict[str, Any] | None,
    pipeline_url: str,
    pipeline_request: dict[str, Any] | None,
    task_request: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """合并出本次爬取最终的请求上下文。

    优先级 (后者覆盖前者): crawler 默认 < pipeline.request < task.request
    headers / params 做浅合并, url / body / body_type 取最高优先级的非空值。
    """
    crawler_config = crawler_config or {}
    pipeline_request = pipeline_request or {}
    task_request = task_request or {}

    headers = _merge_dict(crawler_config.get("headers"), pipeline_request.get("headers"))
    headers = _merge_dict(headers, task_request.get("headers"))

    params = _merge_dict(pipeline_request.get("params"), task_request.get("params"))

    body = task_request.get("body")
    if body is None:
        body = pipeline_request.get("body")

    body_type = (
        task_request.get("body_type")
        or pipeline_request.get("body_type")
        or "json"
    )

    url = task_request.get("url") or pipeline_url

    return {
        "url": url,
        "method": str(crawler_config.get("method", "GET")).upper(),
        "headers": headers,
        "params": params,
        "body": body,
        "body_type": body_type,
        "timeout": float(crawler_config.get("timeout", 30)),
        "encoding": crawler_config.get("encoding"),
    }

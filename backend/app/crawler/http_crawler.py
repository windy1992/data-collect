from typing import Any

import httpx

from app.core.registry import crawler_registry
from app.crawler.base import BaseCrawler, RawResult


@crawler_registry.register("http")
class HttpCrawler(BaseCrawler):
    """通用 HTTP 爬取, 兼容 GET / POST 等方法。

    config (传输层默认值):
        method: GET / POST / PUT / ...
        headers: dict (通用认证 / UA 等)
        timeout: 秒
        encoding: 指定响应编码

    request (来自 pipeline / task 的业务请求, 由 merge_request 合并):
        params: query 参数 dict
        body: 请求体 (json 或 form)
        body_type: json / form
        headers: 覆盖 / 追加请求头
    """

    async def fetch(self, url: str, request: dict[str, Any] | None = None) -> RawResult:
        request = request or {}
        method: str = str(request.get("method", self.config.get("method", "GET"))).upper()
        headers: dict[str, Any] = request.get("headers") or self.config.get("headers") or {}
        params: dict[str, Any] = request.get("params") or {}
        body: Any = request.get("body")
        body_type: str = request.get("body_type", "json")
        timeout: float = float(request.get("timeout", self.config.get("timeout", 30)))
        encoding: str | None = request.get("encoding", self.config.get("encoding"))

        request_kwargs: dict[str, Any] = {
            "headers": headers,
            "params": params,
        }
        if body is not None and method in {"POST", "PUT", "PATCH"}:
            if body_type == "form":
                request_kwargs["data"] = body
            else:
                request_kwargs["json"] = body

        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.request(method, url, **request_kwargs)

        if encoding:
            resp.encoding = encoding

        return RawResult(
            status_code=resp.status_code,
            content=resp.text,
            headers=dict(resp.headers),
            url=str(resp.url),
        )

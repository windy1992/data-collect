from typing import Any

import httpx

from app.core.registry import crawler_registry
from app.crawler.base import BaseCrawler, RawResult


@crawler_registry.register("http")
class HttpCrawler(BaseCrawler):
    """通用 HTTP 爬取, 兼容 GET / POST 等方法。

    config:
        method: GET / POST / PUT / ...
        headers: dict
        params: query 参数 dict
        body: 请求体 (json 或 form)
        body_type: json / form
        timeout: 秒
        encoding: 指定响应编码
    """

    async def fetch(self, url: str) -> RawResult:
        method: str = str(self.config.get("method", "GET")).upper()
        headers: dict[str, Any] = self.config.get("headers") or {}
        params: dict[str, Any] = self.config.get("params") or {}
        body: Any = self.config.get("body")
        body_type: str = self.config.get("body_type", "json")
        timeout: float = float(self.config.get("timeout", 30))
        encoding: str | None = self.config.get("encoding")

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

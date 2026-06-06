from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class RawResult:
    """爬取结果, 流转给 parser。"""

    status_code: int
    content: str
    headers: dict[str, Any] = field(default_factory=dict)
    url: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "status_code": self.status_code,
            "content": self.content,
            "headers": self.headers,
            "url": self.url,
        }


class BaseCrawler(ABC):
    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config or {}

    @abstractmethod
    async def fetch(self, url: str, request: dict[str, Any] | None = None) -> RawResult:
        """根据 url 与请求上下文 request 发起抓取。

        request 由 merge_request 产出, 含 method / headers / params / body /
        body_type / timeout / encoding 等已合并后的最终值。
        """
        ...

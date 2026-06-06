from app.core.registry import crawler_registry, parser_registry, sinker_registry
from app.crawler.base import BaseCrawler
from app.db.models import Crawler, Parser, Sinker
from app.parser.base import BaseParser
from app.sinker.base import BaseSinker

# 触发各实现模块的注册装饰器
import app.crawler  # noqa: F401,E402
import app.parser  # noqa: F401,E402
import app.sinker  # noqa: F401,E402


def build_crawler(crawler: Crawler) -> BaseCrawler:
    return crawler_registry.create(crawler.type, config=crawler.config or {})


def build_parser(parser: Parser) -> BaseParser:
    return parser_registry.create(
        parser.type, rules=parser.rules or {}, script=parser.script
    )


def build_sinker(sinker: Sinker) -> BaseSinker:
    return sinker_registry.create(
        sinker.type,
        conn_config=sinker.conn_config or {},
        target=sinker.target,
        field_map=sinker.field_map or {},
    )

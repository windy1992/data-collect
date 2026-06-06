from typing import Any

from elasticsearch import Elasticsearch, helpers

from app.core.registry import sinker_registry
from app.sinker.base import BaseSinker


@sinker_registry.register("es")
class EsSinker(BaseSinker):
    """写入 Elasticsearch 指定 index。

    conn_config: hosts (list 或 str) / api_key / basic_auth ([user, pass])
    target: index 名
    field_map: {记录字段: 文档字段} (空则原样写入)
    """

    def _client(self) -> Elasticsearch:
        c = self.conn_config
        hosts = c.get("hosts", "http://localhost:9200")
        if isinstance(hosts, str):
            hosts = [hosts]
        kwargs: dict[str, Any] = {"hosts": hosts}
        if c.get("api_key"):
            kwargs["api_key"] = c["api_key"]
        if c.get("basic_auth"):
            kwargs["basic_auth"] = tuple(c["basic_auth"])
        return Elasticsearch(**kwargs)

    def sink(self, records: list[dict[str, Any]]) -> int:
        if not records:
            return 0

        client = self._client()
        try:
            actions = [
                {"_index": self.target, "_source": self.map_record(r)} for r in records
            ]
            success, _ = helpers.bulk(client, actions)
            return success
        finally:
            client.close()

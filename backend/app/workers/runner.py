import asyncio
import logging

from app.config import settings
from app.core import mq
from app.workers.processors import handle_crawl, handle_parse, handle_sink

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("runner")


async def main() -> None:
    await mq.declare_queues()
    await mq.consume(settings.crawl_queue, handle_crawl)
    await mq.consume(settings.parse_queue, handle_parse)
    await mq.consume(settings.sink_queue, handle_sink)
    logger.info("Worker 已启动, 监听队列: %s", mq.ALL_QUEUES)

    stop = asyncio.Event()
    try:
        await stop.wait()
    finally:
        await mq.close_connection()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

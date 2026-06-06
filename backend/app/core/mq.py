import json
from collections.abc import Awaitable, Callable
from typing import Any

import aio_pika
from aio_pika.abc import AbstractIncomingMessage, AbstractRobustConnection

from app.config import settings

_connection: AbstractRobustConnection | None = None

ALL_QUEUES = [settings.crawl_queue, settings.parse_queue, settings.sink_queue]


async def get_connection() -> AbstractRobustConnection:
    global _connection
    if _connection is None or _connection.is_closed:
        _connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    return _connection


async def close_connection() -> None:
    global _connection
    if _connection is not None and not _connection.is_closed:
        await _connection.close()
        _connection = None


async def declare_queues() -> None:
    conn = await get_connection()
    channel = await conn.channel()
    for q in ALL_QUEUES:
        await channel.declare_queue(q, durable=True)
    await channel.close()


async def publish(queue_name: str, message: dict[str, Any]) -> None:
    conn = await get_connection()
    channel = await conn.channel()
    try:
        await channel.declare_queue(queue_name, durable=True)
        await channel.default_exchange.publish(
            aio_pika.Message(
                body=json.dumps(message, ensure_ascii=False).encode("utf-8"),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key=queue_name,
        )
    finally:
        await channel.close()


async def consume(
    queue_name: str,
    handler: Callable[[dict[str, Any]], Awaitable[None]],
    prefetch: int = 1,
) -> None:
    """持续消费队列, 对每条消息调用 handler。handler 异常时也会 ack
    (失败由 handler 内部落库处理, 避免死信循环)。"""
    conn = await get_connection()
    channel = await conn.channel()
    await channel.set_qos(prefetch_count=prefetch)
    queue = await channel.declare_queue(queue_name, durable=True)

    async def _on_message(message: AbstractIncomingMessage) -> None:
        async with message.process(requeue=False):
            payload = json.loads(message.body.decode("utf-8"))
            await handler(payload)

    await queue.consume(_on_message)

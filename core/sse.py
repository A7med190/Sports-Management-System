import json
import logging
from typing import AsyncGenerator, Dict, Any, Optional
from django.conf import settings

logger = logging.getLogger(__name__)


class SSEPublisher:
    _channels: Dict[str, list] = {}

    @classmethod
    def subscribe(cls, channel: str, client_id: str):
        if channel not in cls._channels:
            cls._channels[channel] = []
        if client_id not in cls._channels[channel]:
            cls._channels[channel].append(client_id)

    @classmethod
    def unsubscribe(cls, channel: str, client_id: str):
        if channel in cls._channels and client_id in cls._channels[channel]:
            cls._channels[channel].remove(client_id)

    @classmethod
    def publish(cls, channel: str, event: str, data: Dict[str, Any]):
        message = f'event: {event}\ndata: {json.dumps(data)}\n\n'
        logger.debug(f'SSE published to {channel}: {event}')
        return message

    @classmethod
    def get_channel_clients(cls, channel: str) -> list:
        return cls._channels.get(channel, [])


class SSEManager:
    CHANNEL_PREFIX = 'sse:'

    @classmethod
    def user_channel(cls, user_id: int) -> str:
        return f'{cls.CHANNEL_PREFIX}user:{user_id}'

    @classmethod
    def event_channel(cls, event_id: int) -> str:
        return f'{cls.CHANNEL_PREFIX}event:{event_id}'

    @classmethod
    def match_channel(cls, match_id: int) -> str:
        return f'{cls.CHANNEL_PREFIX}match:{match_id}'

    @classmethod
    def broadcast_event_update(cls, event_id: int, data: Dict[str, Any]):
        return SSEPublisher.publish(
            cls.event_channel(event_id),
            'event_update',
            data
        )

    @classmethod
    def broadcast_match_update(cls, match_id: int, data: Dict[str, Any]):
        return SSEPublisher.publish(
            cls.match_channel(match_id),
            'match_update',
            data
        )

    @classmethod
    def notify_user(cls, user_id: int, notification_type: str, data: Dict[str, Any]):
        return SSEPublisher.publish(
            cls.user_channel(user_id),
            notification_type,
            data
        )


class SSEViewMixin:
    def sse_response(self, events: AsyncGenerator):
        from django.http import StreamingHttpResponse

        def event_stream():
            import asyncio
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            while True:
                try:
                    event_data = loop.run_until_complete(events.__anext__())
                    yield event_data
                except StopAsyncIteration:
                    break
                except Exception as e:
                    logger.error(f'SSE error: {e}')
                    yield f'event: error\ndata: {json.dumps({"error": str(e)})}\n\n'

        return StreamingHttpResponse(
            event_stream(),
            content_type='text/event-stream'
        )

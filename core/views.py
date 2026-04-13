import asyncio
import json
from typing import AsyncGenerator, Dict, Any

from django.http import HttpRequest, StreamingHttpResponse
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from core.sse import SSEManager
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


class SSEView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: HttpRequest) -> StreamingHttpResponse:
        user_id = request.user.id
        channel_name = SSEManager.user_channel(user_id)

        def event_stream():
            channel_layer = get_channel_layer()
            try:
                while True:
                    message = async_to_sync(channel_layer.group_receive)(
                        f'user_{user_id}',
                        timeout=30
                    )
                    if message:
                        yield f"data: {json.dumps(message.get('data', {}))}\n\n"
                    else:
                        yield f": keepalive\n\n"
            except asyncio.TimeoutError:
                yield f": keepalive\n\n"

        response = StreamingHttpResponse(
            event_stream(),
            content_type='text/event-stream'
        )
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response


class EventSSEView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: HttpRequest, event_id: int) -> StreamingHttpResponse:
        channel_layer = get_channel_layer()
        group_name = f'event_{event_id}'

        def event_stream():
            try:
                while True:
                    message = async_to_sync(channel_layer.group_receive)(
                        group_name,
                        timeout=30
                    )
                    if message:
                        yield f"data: {json.dumps(message.get('data', {}))}\n\n"
                    else:
                        yield f": keepalive\n\n"
            except asyncio.TimeoutError:
                yield f": keepalive\n\n"

        response = StreamingHttpResponse(
            event_stream(),
            content_type='text/event-stream'
        )
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response


class MatchSSEView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: HttpRequest, match_id: int) -> StreamingHttpResponse:
        channel_layer = get_channel_layer()
        group_name = f'match_{match_id}'

        def event_stream():
            try:
                while True:
                    message = async_to_sync(channel_layer.group_receive)(
                        group_name,
                        timeout=30
                    )
                    if message:
                        yield f"data: {json.dumps(message.get('data', {}))}\n\n"
                    else:
                        yield f": keepalive\n\n"
            except asyncio.TimeoutError:
                yield f": keepalive\n\n"

        response = StreamingHttpResponse(
            event_stream(),
            content_type='text/event-stream'
        )
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response

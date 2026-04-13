import hashlib
import logging
import uuid
from functools import wraps
from typing import Callable

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse

logger = logging.getLogger(__name__)


class IdempotencyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.cache_timeout = getattr(settings, 'IDEMPOTENCY_CACHE_TIMEOUT', 86400)
        self.header_key = getattr(settings, 'IDEMPOTENCY_HEADER', 'HTTP_X_IDEMPOTENCY_KEY')

    def __call__(self, request):
        if request.method not in ('POST', 'PUT', 'PATCH', 'DELETE'):
            return self.get_response(request)

        idempotency_key = request.META.get(self.header_key)
        if not idempotency_key:
            return self.get_response(request)

        cache_key = f'idempotency:{idempotency_key}'
        cached_response = cache.get(cache_key)

        if cached_response:
            logger.info(f'Idempotency key reused: {idempotency_key}')
            return HttpResponse(
                cached_response['body'],
                status=cached_response['status'],
                content_type=cached_response.get('content_type', 'application/json')
            )

        response = self.get_response(request)

        if response.status_code < 400:
            cache.set(
                cache_key,
                {
                    'body': response.content.decode('utf-8'),
                    'status': response.status_code,
                    'content_type': response.get('Content-Type', 'application/json'),
                },
                self.cache_timeout
            )

        return response


def idempotent_key(key_func: Callable = None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if key_func:
                key = key_func(*args, **kwargs)
            else:
                key = str(uuid.uuid4())
            cache_key = f'idempotent:{func.__name__}:{key}'
            cached_result = cache.get(cache_key)
            if cached_result:
                return cached_result
            result = func(*args, **kwargs)
            cache.set(cache_key, result, 3600)
            return result
        return wrapper
    return decorator

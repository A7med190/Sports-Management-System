import logging
from typing import Callable, Any
from functools import wraps

from django.conf import settings
from django.http import HttpRequest, JsonResponse
from django.core.cache import cache

from core.circuit_breaker import CircuitBreaker

logger = logging.getLogger(__name__)


def with_outbox_transaction(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(*args, **kwargs):
        from django.db import transaction
        with transaction.atomic():
            return func(*args, **kwargs)
    return wrapper


def cached_view(cache_timeout: int = 300, cache_key_prefix: str = 'view'):
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(request: HttpRequest, *args, **kwargs) -> Any:
            cache_key = f'{cache_key_prefix}:{request.path}:{request.GET.urlencode()}'
            cached_response = cache.get(cache_key)
            if cached_response:
                return JsonResponse(cached_response['data'], status=cached_response.get('status', 200))
            
            response = func(request, *args, **kwargs)
            
            if hasattr(response, 'content'):
                try:
                    cache.set(cache_key, {
                        'data': response.json() if hasattr(response, 'json') else {},
                        'status': response.status_code
                    }, cache_timeout)
                except Exception:
                    pass
            
            return response
        return wrapper
    return decorator


class RateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.rate_limit = getattr(settings, 'RATE_LIMIT_REQUESTS', 100)
        self.rate_window = getattr(settings, 'RATE_LIMIT_WINDOW', 60)

    def __call__(self, request):
        if not hasattr(request, 'user') or not request.user.is_authenticated:
            return self.get_response(request)

        cache_key = f'ratelimit:{request.user.id}'
        current = cache.get(cache_key, 0)

        if current >= self.rate_limit:
            return JsonResponse(
                {'error': 'Rate limit exceeded'},
                status=429
            )

        cache.set(cache_key, current + 1, self.rate_window)
        return self.get_response(request)


def require_service_health(service_name: str):
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            status = CircuitBreaker.get_status(service_name)
            if status['state'] == 'OPEN':
                return JsonResponse(
                    {'error': f'Service {service_name} is temporarily unavailable'},
                    status=503
                )
            return func(*args, **kwargs)
        return wrapper
    return decorator

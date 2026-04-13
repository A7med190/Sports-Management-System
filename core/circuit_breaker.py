import logging
from functools import wraps
from time import sleep
from typing import Any, Callable, Optional
from django.conf import settings

import pybreaker

logger = logging.getLogger(__name__)


class CircuitBreakerConfig:
    FAILURE_THRESHOLD = getattr(settings, 'CIRCUIT_BREAKER_FAILURES', 5)
    RECOVERY_TIMEOUT = getattr(settings, 'CIRCUIT_BREAKER_TIMEOUT', 60)
    EXPECTED_EXCEPTIONS = (
        ConnectionError,
        TimeoutError,
        Exception,
    )


class CircuitBreaker:
    _breakers = {}

    @classmethod
    def get_breaker(cls, name: str, **kwargs):
        if name not in cls._breakers:
            cls._breakers[name] = pybreaker.CircuitBreaker(
                fail_max=kwargs.get('fail_max', CircuitBreakerConfig.FAILURE_THRESHOLD),
                reset_timeout=kwargs.get('reset_timeout', CircuitBreakerConfig.RECOVERY_TIMEOUT),
                exclude=kwargs.get('exclude', CircuitBreakerConfig.EXPECTED_EXCEPTIONS),
            )
        return cls._breakers[name]

    @classmethod
    def call(cls, name: str, func: Callable, *args, **kwargs) -> Any:
        breaker = cls.get_breaker(name)
        return breaker.call(func, *args, **kwargs)

    @classmethod
    def wrapped(cls, name: str, **kwargs):
        breaker = cls.get_breaker(name, **kwargs)

        def decorator(func: Callable):
            @wraps(func)
            def wrapper(*args, **kw):
                return breaker.call(func, *args, **kw)
            return wrapper
        return decorator

    @classmethod
    def get_status(cls, name: str) -> dict:
        if name not in cls._breakers:
            return {'state': 'NOT_INITIALIZED'}
        breaker = cls._breakers[name]
        return {
            'state': breaker.current_state.name,
            'failures': breaker.failures,
            'fail_max': breaker.fail_max,
        }

    @classmethod
    def reset(cls, name: str):
        if name in cls._breakers:
            cls._breakers[name].reset()


def circuit_breaker(name: str, **kwargs):
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kw):
            return CircuitBreaker.wrapped(name, **kwargs)(func)(*args, **kw)
        return wrapper
    return decorator

import logging
import signal
import sys
from typing import Callable

logger = logging.getLogger(__name__)


class GracefulShutdown:
    _shutdown_callbacks = []
    _is_shutting_down = False

    @classmethod
    def register(cls, callback: Callable, *args, **kwargs):
        cls._shutdown_callbacks.append((callback, args, kwargs))

    @classmethod
    def shutdown(cls, signum=None, frame=None):
        if cls._is_shutting_down:
            return
        cls._is_shutting_down = True
        logger.info('Initiating graceful shutdown...')

        for callback, args, kwargs in cls._shutdown_callbacks:
            try:
                callback(*args, **kwargs)
            except Exception as e:
                logger.error(f'Error during shutdown callback {callback.__name__}: {e}')

        logger.info('Graceful shutdown complete.')
        sys.exit(0)


def setup_signal_handlers():
    if sys.platform != 'win32':
        signal.signal(signal.SIGTERM, GracefulShutdown.shutdown)
        signal.signal(signal.SIGINT, GracefulShutdown.shutdown)
        try:
            signal.signal(signal.SIGUSR1, GracefulShutdown.shutdown)
        except (AttributeError, OSError):
            pass


def on_shutdown(callback: Callable):
    GracefulShutdown.register(callback)
    return callback

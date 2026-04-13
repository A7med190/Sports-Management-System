import logging
from django.core.management.base import BaseCommand
from core.shutdown import setup_signal_handlers, GracefulShutdown

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Setup graceful shutdown signal handlers for the application'

    def handle(self, *args, **options):
        setup_signal_handlers()
        GracefulShutdown.register(self._cleanup)
        self.stdout.write(self.style.SUCCESS('Graceful shutdown handlers registered'))

    def _cleanup(self):
        logger.info('Application cleanup completed')

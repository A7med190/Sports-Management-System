import logging
from django.core.management.base import BaseCommand
from core.circuit_breaker import CircuitBreaker

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Check circuit breaker status'

    def add_arguments(self, parser):
        parser.add_argument('--name', type=str, help='Specific circuit breaker name to check')

    def handle(self, *args, **options):
        name = options.get('name')
        
        if name:
            status = CircuitBreaker.get_status(name)
            self.stdout.write(f"Circuit breaker '{name}': {status}")
        else:
            self.stdout.write('All circuit breakers:')
            for breaker_name in CircuitBreaker._breakers:
                status = CircuitBreaker.get_status(breaker_name)
                self.stdout.write(f"  {breaker_name}: {status}")

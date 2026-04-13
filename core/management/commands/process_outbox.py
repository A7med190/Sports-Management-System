import logging
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.outbox import OutboxMessage, outbox_processor
from core.webhooks import WebhookEvent, WebhookSubscription, WebhookDelivery

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Process outbox messages and webhook deliveries'

    def add_arguments(self, parser):
        parser.add_argument('--batch-size', type=int, default=100, help='Number of messages to process per batch')
        parser.add_argument('--continuous', action='store_true', help='Run continuously')
        parser.add_argument('--interval', type=int, default=5, help='Seconds between batches in continuous mode')

    def handle(self, *args, **options):
        batch_size = options['batch_size']
        continuous = options['continuous']
        interval = options['interval']

        self.stdout.write(self.style.SUCCESS('Starting outbox processor...'))

        def process_outbox():
            messages = OutboxMessage.objects.filter(
                is_processed=False,
                scheduled_at__lte=timezone.now()
            ).order_by('scheduled_at')[:batch_size]

            for message in messages:
                try:
                    outbox_processor.process(message)
                    logger.info(f'Processed outbox message: {message}')
                except Exception as e:
                    logger.error(f'Failed to process outbox message {message.pk}: {e}')

        def process_webhooks():
            subscriptions = WebhookSubscription.objects.filter(is_active=True)

            for subscription in subscriptions:
                events = WebhookEvent.objects.filter(
                    is_delivered=False,
                    attempts__lt=3
                ).exclude(
                    id__in=WebhookDelivery.objects.filter(
                        subscription=subscription
                    ).values_list('event_id', flat=True)
                )[:batch_size]

                for event in events:
                    delivery = WebhookDelivery(subscription, event)
                    delivery.deliver()
                    logger.info(f'Delivered webhook event: {event}')

        if continuous:
            import time
            while True:
                process_outbox()
                process_webhooks()
                time.sleep(interval)
        else:
            process_outbox()
            process_webhooks()
            self.stdout.write(self.style.SUCCESS('Processing complete.'))

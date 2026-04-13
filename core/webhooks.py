import hashlib
import hmac
import json
import logging
import threading
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.db import models

logger = logging.getLogger(__name__)


class WebhookEvent(models.Model):
    EVENT_TYPES = (
        ('event.created', 'Event Created'),
        ('event.updated', 'Event Updated'),
        ('event.deleted', 'Event Deleted'),
        ('registration.created', 'Registration Created'),
        ('registration.updated', 'Registration Updated'),
        ('registration.cancelled', 'Registration Cancelled'),
        ('payment.completed', 'Payment Completed'),
        ('payment.failed', 'Payment Failed'),
        ('match.started', 'Match Started'),
        ('match.completed', 'Match Completed'),
        ('notification.sent', 'Notification Sent'),
    )

    event_type = models.CharField(max_length=50, choices=EVENT_TYPES)
    payload = models.JSONField()
    headers = models.JSONField(default=dict)
    attempts = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=3)
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    response_status = models.PositiveIntegerField(null=True, blank=True)
    response_body = models.TextField(blank=True, default='')
    error_message = models.TextField(blank=True, default='')
    is_delivered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'webhook_events'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.event_type} - {self.created_at}'


class WebhookSubscription(models.Model):
    url = models.URLField(max_length=500)
    event_types = models.JSONField(default=list)
    secret = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'webhook_subscriptions'

    def __str__(self):
        return f'{self.url} - {", ".join(self.event_types)}'


class WebhookDelivery:
    def __init__(self, subscription: WebhookSubscription, event: WebhookEvent):
        self.subscription = subscription
        self.event = event

    def _generate_signature(self, payload: str) -> str:
        secret = self.subscription.secret or settings.SECRET_KEY
        return hmac.new(
            secret.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()

    def _prepare_headers(self) -> Dict[str, str]:
        payload = json.dumps(self.event.payload)
        signature = self._generate_signature(payload)
        return {
            'Content-Type': 'application/json',
            'X-Webhook-Signature': f'sha256={signature}',
            'X-Webhook-Event': self.event.event_type,
            'X-Webhook-Delivery': str(self.event.pk),
        }

    def deliver(self) -> bool:
        import requests
        from django.utils import timezone

        payload = json.dumps(self.event.payload)
        headers = self._prepare_headers()

        try:
            response = requests.post(
                self.subscription.url,
                data=payload,
                headers=headers,
                timeout=30
            )
            self.event.attempts += 1
            self.event.last_attempt_at = timezone.now()
            self.event.response_status = response.status_code
            self.event.response_body = response.text[:2000]
            self.event.is_delivered = 200 <= response.status_code < 300
            self.event.save()
            return self.event.is_delivered
        except Exception as e:
            self.event.attempts += 1
            self.event.last_attempt_at = timezone.now()
            self.event.error_message = str(e)
            self.event.save()
            logger.error(f'Webhook delivery failed: {e}')
            return False


class WebhookManager:
    _handlers: Dict[str, List[Callable]] = {}

    @classmethod
    def register(cls, event_type: str, handler: Callable):
        if event_type not in cls._handlers:
            cls._handlers[event_type] = []
        cls._handlers[event_type].append(handler)

    @classmethod
    def emit(cls, event_type: str, payload: Dict[str, Any], headers: Optional[Dict] = None):
        from django.utils import timezone

        event = WebhookEvent.objects.create(
            event_type=event_type,
            payload=payload,
            headers=headers or {}
        )

        subscriptions = WebhookSubscription.objects.filter(
            is_active=True,
            event_types__contains=[event_type]
        )

        for subscription in subscriptions:
            delivery = WebhookDelivery(subscription, event)
            thread = threading.Thread(target=delivery.deliver)
            thread.start()

        if event_type in cls._handlers:
            for handler in cls._handlers[event_type]:
                try:
                    handler(payload)
                except Exception as e:
                    logger.error(f'Webhook handler error: {e}')

        return event


def webhook_handler(event_type: str):
    def decorator(func: Callable):
        WebhookManager.register(event_type, func)
        return func
    return decorator

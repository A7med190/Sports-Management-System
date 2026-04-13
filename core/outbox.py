import json
import logging
import threading
from datetime import timedelta
from typing import Any, Dict, Optional

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


class OutboxMessage(models.Model):
    MESSAGE_TYPES = (
        ('email', 'Email'),
        ('notification', 'Notification'),
        ('webhook', 'Webhook'),
        ('event', 'Event'),
    )

    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES)
    event_type = models.CharField(max_length=100)
    payload = models.JSONField()
    headers = models.JSONField(default=dict)
    retry_count = models.PositiveIntegerField(default=0)
    max_retries = models.PositiveIntegerField(default=5)
    scheduled_at = models.DateTimeField(default=timezone.now)
    processed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True, default='')
    is_processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'outbox_messages'
        ordering = ['scheduled_at']
        indexes = [
            models.Index(fields=['is_processed', 'scheduled_at']),
        ]

    def __str__(self):
        return f'{self.message_type}:{self.event_type} - {self.created_at}'

    @property
    def can_retry(self):
        return self.retry_count < self.max_retries and not self.is_processed

    def mark_processed(self):
        self.is_processed = True
        self.processed_at = timezone.now()
        self.save(update_fields=['is_processed', 'processed_at'])

    def mark_failed(self, error: str):
        self.retry_count += 1
        self.error_message = error
        if not self.can_retry:
            self.is_processed = True
            self.processed_at = timezone.now()
        self.save(update_fields=['retry_count', 'error_message', 'is_processed', 'processed_at'])


class OutboxProcessor:
    def __init__(self):
        self.handlers = {}

    def register_handler(self, message_type: str, event_type: str, handler):
        key = f'{message_type}:{event_type}'
        self.handlers[key] = handler

    def process(self, message: OutboxMessage) -> bool:
        key = f'{message.message_type}:{message.event_type}'
        handler = self.handlers.get(key)
        if handler:
            try:
                handler(message.payload, message.headers)
                message.mark_processed()
                return True
            except Exception as e:
                message.mark_failed(str(e))
                logger.error(f'Outbox processing failed: {e}')
                return False
        logger.warning(f'No handler for {key}')
        message.mark_processed()
        return True


outbox_processor = OutboxProcessor()


class OutboxManager:
    @staticmethod
    def create_message(
        message_type: str,
        event_type: str,
        payload: Dict[str, Any],
        headers: Optional[Dict] = None,
        scheduled_at: Optional[timezone.datetime] = None,
        immediate: bool = False
    ):
        message = OutboxMessage.objects.create(
            message_type=message_type,
            event_type=event_type,
            payload=payload,
            headers=headers or {},
            scheduled_at=scheduled_at or timezone.now() if immediate else timezone.now()
        )

        if immediate:
            OutboxManager.process_immediate(message)

        return message

    @staticmethod
    def process_immediate(message: OutboxMessage):
        from django.db import transaction
        with transaction.atomic():
            message.refresh_from_db()
            if not message.is_processed:
                outbox_processor.process(message)

    @classmethod
    def publish_event(cls, event_type: str, payload: Dict[str, Any], immediate: bool = True):
        return cls.create_message('event', event_type, payload, immediate=immediate)

    @classmethod
    def send_email(cls, to: str, subject: str, body: str, scheduled_at: Optional[timezone.datetime] = None):
        return cls.create_message(
            'email', 'send',
            {'to': to, 'subject': subject, 'body': body},
            scheduled_at=scheduled_at
        )

    @classmethod
    def create_notification(cls, user_id: int, title: str, message: str, notification_type: str = 'info'):
        return cls.create_message(
            'notification', 'create',
            {
                'user_id': user_id,
                'title': title,
                'message': message,
                'type': notification_type
            }
        )


def outbox_handler(message_type: str, event_type: str):
    def decorator(func):
        outbox_processor.register_handler(f'{message_type}:{event_type}', func)
        return func
    return decorator


def with_outbox(func):
    from django.db import transaction
    def wrapper(*args, **kwargs):
        with transaction.atomic():
            result = func(*args, **kwargs)
        return result
    return wrapper

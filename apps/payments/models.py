from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils import timezone as tz

from core.soft_delete import BaseSoftDeleteModel


class Payment(BaseSoftDeleteModel):
    METHOD_CHOICES = (
        ('STRIPE', 'Stripe'),
        ('PAYPAL', 'PayPal'),
        ('MANUAL', 'Manual'),
    )

    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('REFUNDED', 'Refunded'),
        ('PARTIALLY_REFUNDED', 'Partially Refunded'),
    )

    registration = models.OneToOneField('registrations.Registration', on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2, db_index=True)
    currency = models.CharField(max_length=3, default='USD')
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='STRIPE')
    transaction_id = models.CharField(max_length=255, blank=True, default='', db_index=True)
    provider = models.CharField(max_length=50, blank=True, default='stripe')
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='PENDING', db_index=True)
    paid_at = models.DateTimeField(blank=True, null=True)
    refunded_at = models.DateTimeField(blank=True, null=True)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'payments'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['transaction_id']),
            models.Index(fields=['registration', 'status']),
        ]

    def __str__(self):
        return f'{self.amount} {self.currency} - {self.registration}'

    def on_post_save(self, created):
        from core.webhooks import WebhookManager
        if self.status == 'COMPLETED':
            WebhookManager.emit('payment.completed', {
                'payment_id': self.pk,
                'registration_id': self.registration_id,
                'amount': str(self.amount),
                'currency': self.currency,
            })
        elif self.status == 'FAILED':
            WebhookManager.emit('payment.failed', {
                'payment_id': self.pk,
                'registration_id': self.registration_id,
            })

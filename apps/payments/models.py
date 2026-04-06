from django.db import models


class Payment(models.Model):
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
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='USD')
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='STRIPE')
    transaction_id = models.CharField(max_length=255, blank=True, default='')
    provider = models.CharField(max_length=50, blank=True, default='stripe')
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='PENDING')
    paid_at = models.DateTimeField(blank=True, null=True)
    refunded_at = models.DateTimeField(blank=True, null=True)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'payments'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.amount} {self.currency} - {self.registration}'

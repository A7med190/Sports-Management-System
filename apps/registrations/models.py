from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

from core.soft_delete import BaseSoftDeleteModel


class Registration(BaseSoftDeleteModel):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled'),
        ('WAITLISTED', 'Waitlisted'),
    )

    PAYMENT_STATUS_CHOICES = (
        ('UNPAID', 'Unpaid'),
        ('PAID', 'Paid'),
        ('REFUNDED', 'Refunded'),
        ('PARTIALLY_PAID', 'Partially Paid'),
    )

    event = models.ForeignKey('events.Event', on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='registrations')
    team = models.ForeignKey('teams.Team', on_delete=models.CASCADE, null=True, blank=True, related_name='registrations')
    category = models.ForeignKey('events.Category', on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING', db_index=True)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='UNPAID', db_index=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)
    cancellation_reason = models.TextField(blank=True, default='')
    notes = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'registrations'
        ordering = ['-registered_at']
        unique_together = ('event', 'user')
        indexes = [
            models.Index(fields=['event', 'status']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['payment_status']),
            models.Index(fields=['registered_at', 'status']),
        ]

    def __str__(self):
        participant = self.user.email if self.user else self.team.name
        return f'{participant} - {self.event.name}'

    def clean(self):
        if self.user and self.team:
            raise ValidationError('Cannot register both user and team.')
        if not self.user and not self.team:
            raise ValidationError('Must register either a user or a team.')

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        old_status = None
        if not is_new:
            old_status = Registration.all_objects.get(pk=self.pk).status
        
        super().save(*args, **kwargs)
        
        if is_new and self.status == 'APPROVED':
            self.event.current_participants += 1
            self.event.save(update_fields=['current_participants'])
        
        if old_status and old_status != self.status:
            if old_status == 'APPROVED' and self.status != 'APPROVED':
                self.event.current_participants = max(0, self.event.current_participants - 1)
                self.event.save(update_fields=['current_participants'])
            elif old_status != 'APPROVED' and self.status == 'APPROVED':
                self.event.current_participants += 1
                self.event.save(update_fields=['current_participants'])

    def on_post_save(self, created):
        from core.webhooks import WebhookManager
        event_type = 'registration.created' if created else 'registration.updated'
        WebhookManager.emit(event_type, {
            'registration_id': self.pk,
            'event_id': self.event_id,
            'user_id': self.user_id,
            'status': self.status,
        })

    def on_pre_delete(self):
        from core.webhooks import WebhookManager
        WebhookManager.emit('registration.cancelled', {
            'registration_id': self.pk,
            'event_id': self.event_id,
            'user_id': self.user_id,
        })

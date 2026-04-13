from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone as tz

from core.utils import generate_unique_slug
from core.soft_delete import BaseSoftDeleteModel
from core.sse import SSEManager


class Event(BaseSoftDeleteModel):
    STATUS_CHOICES = (
        ('DRAFT', 'Draft'),
        ('PUBLISHED', 'Published'),
        ('REGISTRATION_OPEN', 'Registration Open'),
        ('REGISTRATION_CLOSED', 'Registration Closed'),
        ('ONGOING', 'Ongoing'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
        ('POSTPONED', 'Postponed'),
    )

    name = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=275, unique=True, blank=True)
    sport = models.ForeignKey('sports.Sport', on_delete=models.PROTECT, related_name='events')
    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='organized_events')
    venue = models.ForeignKey('venues.Venue', on_delete=models.PROTECT, related_name='events')
    description = models.TextField(blank=True, default='')
    banner = models.ImageField(upload_to='events/banners/', blank=True, null=True)
    start_date = models.DateTimeField(db_index=True)
    end_date = models.DateTimeField()
    registration_start = models.DateTimeField()
    registration_end = models.DateTimeField()
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='DRAFT', db_index=True)
    max_participants = models.PositiveIntegerField(default=0)
    current_participants = models.PositiveIntegerField(default=0)
    entry_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    rules = models.TextField(blank=True, default='')
    prize_info = models.JSONField(default=dict, blank=True)
    is_public = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'events'
        ordering = ['-start_date']
        indexes = [
            models.Index(fields=['status', 'start_date']),
            models.Index(fields=['sport', 'status']),
            models.Index(fields=['organizer']),
            models.Index(fields=['start_date', 'end_date']),
            models.Index(fields=['status', 'is_public']),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Event, self.name)
        super().save(*args, **kwargs)

    def clean(self):
        if self.end_date and self.start_date and self.end_date <= self.start_date:
            raise ValidationError({'end_date': 'End date must be after start date.'})
        if self.registration_end and self.registration_start and self.registration_end <= self.registration_start:
            raise ValidationError({'registration_end': 'Registration end must be after registration start.'})
        if self.registration_end and self.start_date and self.registration_end >= self.start_date:
            raise ValidationError({'registration_end': 'Registration must close before event starts.'})

    def can_register(self):
        now = tz.now()
        return self.status == 'REGISTRATION_OPEN' and self.registration_start <= now <= self.registration_end

    def is_full(self):
        if self.max_participants == 0:
            return False
        return self.current_participants >= self.max_participants

    VALID_TRANSITIONS = {
        'DRAFT': ['PUBLISHED', 'CANCELLED'],
        'PUBLISHED': ['REGISTRATION_OPEN', 'CANCELLED', 'POSTPONED'],
        'REGISTRATION_OPEN': ['REGISTRATION_CLOSED', 'CANCELLED', 'POSTPONED'],
        'REGISTRATION_CLOSED': ['ONGOING', 'CANCELLED', 'POSTPONED'],
        'ONGOING': ['COMPLETED', 'CANCELLED'],
        'COMPLETED': [],
        'CANCELLED': [],
        'POSTPONED': ['REGISTRATION_OPEN', 'CANCELLED'],
    }

    def transition_to(self, new_status):
        if new_status not in self.VALID_TRANSITIONS.get(self.status, []):
            raise ValidationError(f'Cannot transition from {self.status} to {new_status}.')
        old_status = self.status
        self.status = new_status
        self.save(update_fields=['status', 'updated_at'])
        
        SSEManager.broadcast_event_update(self.pk, {
            'event_id': self.pk,
            'old_status': old_status,
            'new_status': self.status,
        })

    def on_post_save(self, created):
        from core.webhooks import WebhookManager
        from core.outbox import OutboxManager
        
        event_type = 'event.created' if created else 'event.updated'
        payload = {
            'event_id': self.pk,
            'name': self.name,
            'status': self.status,
            'start_date': self.start_date.isoformat() if self.start_date else None,
        }
        
        WebhookManager.emit(event_type, payload)
        OutboxManager.publish_event(event_type, payload)


class EventImage(BaseSoftDeleteModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='gallery')
    image = models.ImageField(upload_to='events/gallery/')
    caption = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'event_images'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['event', 'created_at'])]

    def __str__(self):
        return f'Image for {self.event.name}'


class Category(BaseSoftDeleteModel):
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('BOTH', 'Both'),
    )

    name = models.CharField(max_length=100, db_index=True)
    sport = models.ForeignKey('sports.Sport', on_delete=models.CASCADE, related_name='categories')
    age_min = models.PositiveIntegerField(default=0)
    age_max = models.PositiveIntegerField(default=100)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='BOTH')
    weight_class = models.CharField(max_length=50, blank=True, default='')
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'categories'
        ordering = ['name']
        unique_together = ('name', 'sport')
        indexes = [
            models.Index(fields=['sport', 'is_active']),
            models.Index(fields=['age_min', 'age_max']),
        ]

    def __str__(self):
        return f'{self.name} ({self.sport.name})'

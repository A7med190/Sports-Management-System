from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

from core.soft_delete import BaseSoftDeleteModel


class User(BaseSoftDeleteModel, AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('ORGANIZER', 'Organizer'),
        ('ATHLETE', 'Athlete'),
        ('COACH', 'Coach'),
        ('SPECTATOR', 'Spectator'),
        ('OFFICIAL', 'Official'),
    )

    email = models.EmailField(unique=True, db_index=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='ATHLETE')
    phone = models.CharField(max_length=20, blank=True, default='')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    bio = models.TextField(blank=True, default='')
    is_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True, db_index=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'users'
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['role', 'is_active']),
            models.Index(fields=['email', 'is_active']),
        ]

    def __str__(self):
        return f'{self.email} ({self.role})'

    @property
    def is_admin(self):
        return self.role == 'ADMIN'

    @property
    def is_organizer(self):
        return self.role in ('ADMIN', 'ORGANIZER')

    def on_post_save(self, created):
        from core.webhooks import WebhookManager
        WebhookManager.emit('user.created' if created else 'user.updated', {
            'user_id': self.pk,
            'email': self.email,
            'role': self.role,
        })


class Profile(BaseSoftDeleteModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    address = models.CharField(max_length=255, blank=True, default='')
    city = models.CharField(max_length=100, blank=True, default='', db_index=True)
    country = models.CharField(max_length=100, blank=True, default='', db_index=True)
    emergency_contact_name = models.CharField(max_length=100, blank=True, default='')
    emergency_contact_phone = models.CharField(max_length=20, blank=True, default='')
    medical_info = models.TextField(blank=True, default='')
    verification_token = models.CharField(max_length=255, blank=True, null=True)
    reset_token = models.CharField(max_length=255, blank=True, null=True)
    reset_token_expires = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_profiles'

    def __str__(self):
        return f'Profile of {self.user.email}'

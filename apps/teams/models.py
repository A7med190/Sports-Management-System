from django.db import models
from django.conf import settings
from core.utils import generate_unique_slug

from core.soft_delete import BaseSoftDeleteModel


class Team(BaseSoftDeleteModel):
    name = models.CharField(max_length=200, db_index=True)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    sport = models.ForeignKey('sports.Sport', on_delete=models.PROTECT, related_name='teams')
    coach = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='coached_teams')
    logo = models.ImageField(upload_to='teams/logos/', blank=True, null=True)
    description = models.TextField(blank=True, default='')
    founded_date = models.DateField(blank=True, null=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='teams_created')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'teams'
        ordering = ['name']
        indexes = [
            models.Index(fields=['sport', 'is_active']),
            models.Index(fields=['name', 'is_active']),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Team, self.name)
        super().save(*args, **kwargs)

    def on_post_save(self, created):
        from core.webhooks import WebhookManager
        WebhookManager.emit('team.created' if created else 'team.updated', {
            'team_id': self.pk,
            'name': self.name,
        })


class TeamMember(BaseSoftDeleteModel):
    ROLE_CHOICES = (
        ('CAPTAIN', 'Captain'),
        ('PLAYER', 'Player'),
    )

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='team_memberships')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='PLAYER', db_index=True)
    jersey_number = models.PositiveIntegerField(blank=True, null=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = 'team_members'
        unique_together = ('team', 'user')
        ordering = ['role', 'jersey_number']
        indexes = [
            models.Index(fields=['team', 'is_active']),
            models.Index(fields=['user', 'is_active']),
        ]

    def __str__(self):
        return f'{self.user.email} - {self.team.name}'

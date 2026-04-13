from django.db import models
from django.conf import settings

from core.soft_delete import BaseSoftDeleteModel
from core.sse import SSEManager


class Match(BaseSoftDeleteModel):
    STATUS_CHOICES = (
        ('SCHEDULED', 'Scheduled'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('POSTPONED', 'Postponed'),
        ('CANCELLED', 'Cancelled'),
        ('WALKOVER', 'Walkover'),
    )

    MATCH_TYPE_CHOICES = (
        ('SINGLE', 'Single'),
        ('GROUP', 'Group'),
        ('QUARTER_FINAL', 'Quarter Final'),
        ('SEMI_FINAL', 'Semi Final'),
        ('FINAL', 'Final'),
        ('THIRD_PLACE', 'Third Place'),
    )

    event = models.ForeignKey('events.Event', on_delete=models.CASCADE, related_name='matches')
    category = models.ForeignKey('events.Category', on_delete=models.SET_NULL, null=True, blank=True)
    team_a = models.ForeignKey('teams.Team', on_delete=models.SET_NULL, null=True, blank=True, related_name='matches_as_a')
    team_b = models.ForeignKey('teams.Team', on_delete=models.SET_NULL, null=True, blank=True, related_name='matches_as_b')
    participant_a = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='matches_as_a')
    participant_b = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='matches_as_b')
    venue = models.ForeignKey('venues.Venue', on_delete=models.SET_NULL, null=True, blank=True)
    scheduled_time = models.DateTimeField(db_index=True)
    round_number = models.PositiveIntegerField(default=1)
    group_name = models.CharField(max_length=50, blank=True, default='', db_index=True)
    match_type = models.CharField(max_length=20, choices=MATCH_TYPE_CHOICES, default='SINGLE', db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SCHEDULED', db_index=True)
    winner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='matches_won')
    winner_team = models.ForeignKey('teams.Team', on_delete=models.SET_NULL, null=True, blank=True, related_name='matches_won')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'matches'
        ordering = ['scheduled_time']
        indexes = [
            models.Index(fields=['event', 'status']),
            models.Index(fields=['scheduled_time']),
            models.Index(fields=['status', 'match_type']),
            models.Index(fields=['event', 'round_number']),
        ]

    def __str__(self):
        a = self.team_a.name if self.team_a else (self.participant_a.email if self.participant_a else 'TBD')
        b = self.team_b.name if self.team_b else (self.participant_b.email if self.participant_b else 'TBD')
        return f'{a} vs {b} - {self.event.name}'

    VALID_TRANSITIONS = {
        'SCHEDULED': ['IN_PROGRESS', 'POSTPONED', 'CANCELLED'],
        'IN_PROGRESS': ['COMPLETED', 'CANCELLED'],
        'COMPLETED': [],
        'POSTPONED': ['SCHEDULED', 'CANCELLED'],
        'CANCELLED': [],
        'WALKOVER': [],
    }

    def transition_to(self, new_status):
        if new_status not in self.VALID_TRANSITIONS.get(self.status, []):
            raise ValueError(f'Cannot transition from {self.status} to {new_status}.')
        old_status = self.status
        self.status = new_status
        self.save(update_fields=['status', 'updated_at'])
        
        SSEManager.broadcast_match_update(self.pk, {
            'match_id': self.pk,
            'old_status': old_status,
            'new_status': self.status,
        })

    def on_post_save(self, created):
        from core.webhooks import WebhookManager
        if self.status == 'IN_PROGRESS' and not created:
            WebhookManager.emit('match.started', {
                'match_id': self.pk,
                'event_id': self.event_id,
            })
        elif self.status == 'COMPLETED':
            WebhookManager.emit('match.completed', {
                'match_id': self.pk,
                'event_id': self.event_id,
            })


class Bracket(BaseSoftDeleteModel):
    TYPE_CHOICES = (
        ('SINGLE_ELIMINATION', 'Single Elimination'),
        ('DOUBLE_ELIMINATION', 'Double Elimination'),
        ('ROUND_ROBIN', 'Round Robin'),
    )

    event = models.ForeignKey('events.Event', on_delete=models.CASCADE, related_name='brackets')
    category = models.ForeignKey('events.Category', on_delete=models.CASCADE, related_name='brackets')
    type = models.CharField(max_length=30, choices=TYPE_CHOICES, db_index=True)
    config = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'brackets'
        unique_together = ('event', 'category')
        indexes = [
            models.Index(fields=['event', 'type']),
        ]

    def __str__(self):
        return f'{self.type} - {self.event.name} ({self.category.name})'

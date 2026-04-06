from django.db import models
from django.conf import settings


class Result(models.Model):
    match = models.OneToOneField('matches.Match', on_delete=models.CASCADE, related_name='result')
    score_a = models.CharField(max_length=50, blank=True, default='')
    score_b = models.CharField(max_length=50, blank=True, default='')
    winner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='results_won')
    winner_team = models.ForeignKey('teams.Team', on_delete=models.SET_NULL, null=True, blank=True, related_name='results_won')
    statistics = models.JSONField(default=dict, blank=True)
    details = models.JSONField(default=dict, blank=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='results_verified')
    verified_at = models.DateTimeField(blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'results'

    def __str__(self):
        return f'Result for {self.match}'


class ResultDispute(models.Model):
    result = models.ForeignKey(Result, on_delete=models.CASCADE, related_name='disputes')
    team = models.ForeignKey('teams.Team', on_delete=models.CASCADE, null=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    reason = models.TextField()
    status = models.CharField(max_length=20, default='PENDING')
    resolution = models.TextField(blank=True, default='')
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='disputes_resolved')
    resolved_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'result_disputes'

    def __str__(self):
        return f'Dispute for {self.result}'

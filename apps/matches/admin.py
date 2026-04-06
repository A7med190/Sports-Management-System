from django.contrib import admin
from .models import Match, Bracket


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ('id', 'event', 'category', 'team_a', 'team_b', 'status', 'match_type', 'scheduled_time')
    list_filter = ('status', 'match_type', 'event', 'round_number')
    search_fields = ('event__name', 'team_a__name', 'team_b__name')
    date_hierarchy = 'scheduled_time'


@admin.register(Bracket)
class BracketAdmin(admin.ModelAdmin):
    list_display = ('id', 'event', 'category', 'type', 'created_at')
    list_filter = ('type', 'event')

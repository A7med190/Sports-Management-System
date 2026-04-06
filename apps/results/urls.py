from django.urls import path
from .views import (
    ResultCreateView, ResultDetailView, ResultUpdateView, ResultVerifyView,
    ResultDisputeView, LeaderboardView, TeamStandingsView, AthleteStatsView, EventSummaryView,
)

urlpatterns = [
    path('create/', ResultCreateView.as_view(), name='result-create'),
    path('<int:result_id>/', ResultDetailView.as_view(), name='result-detail'),
    path('<int:result_id>/update/', ResultUpdateView.as_view(), name='result-update'),
    path('<int:result_id>/verify/', ResultVerifyView.as_view(), name='result-verify'),
    path('<int:result_id>/dispute/', ResultDisputeView.as_view(), name='result-dispute'),
    path('leaderboard/', LeaderboardView.as_view(), name='leaderboard'),
    path('standings/<int:event_id>/', TeamStandingsView.as_view(), name='team-standings'),
    path('athlete-stats/', AthleteStatsView.as_view(), name='athlete-stats'),
    path('event-summary/<int:event_id>/', EventSummaryView.as_view(), name='event-summary'),
]

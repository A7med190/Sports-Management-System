from django.urls import path
from .views import (
    MatchListView, MatchCreateView, MatchDetailView, MatchUpdateView, MatchDeleteView,
    MatchStartView, MatchCompleteView, MatchPostponeView, MatchCancelView,
    BracketCreateView, BracketDetailView, BracketGenerateView, ScheduleView,
)

urlpatterns = [
    path('', MatchListView.as_view(), name='match-list'),
    path('create/', MatchCreateView.as_view(), name='match-create'),
    path('<int:match_id>/', MatchDetailView.as_view(), name='match-detail'),
    path('<int:match_id>/update/', MatchUpdateView.as_view(), name='match-update'),
    path('<int:match_id>/delete/', MatchDeleteView.as_view(), name='match-delete'),
    path('<int:match_id>/start/', MatchStartView.as_view(), name='match-start'),
    path('<int:match_id>/complete/', MatchCompleteView.as_view(), name='match-complete'),
    path('<int:match_id>/postpone/', MatchPostponeView.as_view(), name='match-postpone'),
    path('<int:match_id>/cancel/', MatchCancelView.as_view(), name='match-cancel'),
    path('brackets/create/', BracketCreateView.as_view(), name='bracket-create'),
    path('brackets/<int:bracket_id>/', BracketDetailView.as_view(), name='bracket-detail'),
    path('event/<int:event_id>/generate-bracket/', BracketGenerateView.as_view(), name='bracket-generate'),
    path('event/<int:event_id>/schedule/', ScheduleView.as_view(), name='schedule'),
]

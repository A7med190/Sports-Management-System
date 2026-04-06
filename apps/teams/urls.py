from django.urls import path
from .views import (
    TeamListView, TeamCreateView, TeamDetailView, TeamUpdateView, TeamDeleteView,
    TeamMemberListView, TeamMemberAddView, TeamMemberRemoveView, TeamMemberUpdateView,
)

urlpatterns = [
    path('', TeamListView.as_view(), name='team-list'),
    path('create/', TeamCreateView.as_view(), name='team-create'),
    path('<int:team_id>/', TeamDetailView.as_view(), name='team-detail'),
    path('<int:team_id>/update/', TeamUpdateView.as_view(), name='team-update'),
    path('<int:team_id>/delete/', TeamDeleteView.as_view(), name='team-delete'),
    path('<int:team_id>/members/', TeamMemberListView.as_view(), name='team-member-list'),
    path('<int:team_id>/members/add/', TeamMemberAddView.as_view(), name='team-member-add'),
    path('<int:team_id>/members/<int:member_id>/remove/', TeamMemberRemoveView.as_view(), name='team-member-remove'),
    path('<int:team_id>/members/<int:member_id>/update/', TeamMemberUpdateView.as_view(), name='team-member-update'),
]

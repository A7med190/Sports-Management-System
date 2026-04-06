from django.urls import path
from .views import SportListView, SportCreateView, SportDetailView, SportUpdateView, SportDeleteView

urlpatterns = [
    path('', SportListView.as_view(), name='sport-list'),
    path('create/', SportCreateView.as_view(), name='sport-create'),
    path('<int:sport_id>/', SportDetailView.as_view(), name='sport-detail'),
    path('<int:sport_id>/update/', SportUpdateView.as_view(), name='sport-update'),
    path('<int:sport_id>/delete/', SportDeleteView.as_view(), name='sport-delete'),
]

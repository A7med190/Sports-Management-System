from django.urls import path
from core.websocket.consumers import NotificationConsumer, EventConsumer, MatchConsumer

websocket_urlpatterns = [
    path('ws/notifications/', NotificationConsumer.as_asgi()),
    path('ws/events/<str:event_id>/', EventConsumer.as_asgi()),
    path('ws/matches/<str:match_id>/', MatchConsumer.as_asgi()),
]

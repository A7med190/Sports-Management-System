from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.core.asgi import get_asgi_application
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sports_management.settings.production')

django_asgi_app = get_asgi_application()

from core.websocket.consumers import NotificationConsumer, EventConsumer, MatchConsumer
from django.urls import path

websocket_urlpatterns = [
    path('ws/notifications/', NotificationConsumer.as_asgi()),
    path('ws/events/<str:event_id>/', EventConsumer.as_asgi()),
    path('ws/matches/<str:match_id>/', MatchConsumer.as_asgi()),
]

application = ProtocolTypeRouter({
    'http': django_asgi_app,
    'websocket': AuthMiddlewareStack(
        URLRouter(websocket_urlpatterns)
    ),
})

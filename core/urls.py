from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.views import SSEView, EventSSEView, MatchSSEView
from core.api import WebhookSubscriptionViewSet, WebhookEventViewSet, WebhookEmitterViewSet

router = DefaultRouter()
router.register(r'webhooks/subscriptions', WebhookSubscriptionViewSet, basename='webhook-subscription')
router.register(r'webhooks/events', WebhookEventViewSet, basename='webhook-event')
router.register(r'webhooks/emit', WebhookEmitterViewSet, basename='webhook-emit')

urlpatterns = [
    path('sse/notifications/', SSEView.as_view(), name='sse-notifications'),
    path('sse/events/<int:event_id>/', EventSSEView.as_view(), name='sse-event'),
    path('sse/matches/<int:match_id>/', MatchSSEView.as_view(), name='sse-match'),
    path('', include(router.urls)),
]

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from core.webhooks import WebhookSubscription, WebhookEvent
from core.webhooks import WebhookManager as WebhookEmitter
from core.serializers import (
    WebhookSubscriptionSerializer,
    WebhookEventSerializer,
    WebhookEmitSerializer
)


class WebhookSubscriptionViewSet(viewsets.ModelViewSet):
    queryset = WebhookSubscription.objects.all()
    serializer_class = WebhookSubscriptionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return super().get_queryset()

    @action(detail=True, methods=['post'], permission_classes=[AllowAny])
    def test(self, request, pk=None):
        subscription = self.get_object()
        
        test_event = WebhookEvent.objects.create(
            event_type='test',
            payload={'test': True, 'message': 'This is a test webhook'},
            headers={}
        )
        
        from core.webhooks import WebhookDelivery
        delivery = WebhookDelivery(subscription, test_event)
        success = delivery.deliver()
        
        return Response({
            'success': success,
            'response_status': test_event.response_status
        })


class WebhookEventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WebhookEvent.objects.all()
    serializer_class = WebhookEventSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=['post'])
    def retry(self, request, pk=None):
        event = self.get_object()
        
        subscriptions = WebhookSubscription.objects.filter(
            is_active=True,
            event_types__contains=[event.event_type]
        )
        
        results = []
        for subscription in subscriptions:
            from core.webhooks import WebhookDelivery
            delivery = WebhookDelivery(subscription, event)
            success = delivery.deliver()
            results.append({'subscription_id': subscription.id, 'success': success})
        
        return Response({'results': results})


class WebhookEmitterViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]

    def create(self, request):
        serializer = WebhookEmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        event_type = serializer.validated_data['event_type']
        payload = serializer.validated_data['payload']
        headers = serializer.validated_data.get('headers', {})
        
        event = WebhookEmitter.emit(event_type, payload, headers)
        
        return Response({
            'event_id': event.pk,
            'event_type': event.event_type,
            'created_at': event.created_at
        }, status=status.HTTP_201_CREATED)

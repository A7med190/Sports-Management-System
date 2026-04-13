from rest_framework import serializers
from core.webhooks import WebhookSubscription, WebhookEvent
from core.outbox import OutboxMessage


class WebhookSubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookSubscription
        fields = [
            'id', 'url', 'event_types', 'secret', 'is_active',
            'description', 'created_at', 'updated_at'
        ]
        extra_kwargs = {
            'secret': {'write_only': True}
        }


class WebhookEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookEvent
        fields = [
            'id', 'event_type', 'payload', 'headers', 'attempts',
            'max_attempts', 'last_attempt_at', 'delivered_at',
            'response_status', 'response_body', 'error_message',
            'is_delivered', 'created_at'
        ]
        read_only_fields = fields


class OutboxMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = OutboxMessage
        fields = [
            'id', 'message_type', 'event_type', 'payload', 'headers',
            'retry_count', 'max_retries', 'scheduled_at', 'processed_at',
            'error_message', 'is_processed', 'created_at'
        ]
        read_only_fields = fields


class WebhookEmitSerializer(serializers.Serializer):
    event_type = serializers.CharField(max_length=100)
    payload = serializers.JSONField()
    headers = serializers.JSONField(required=False, default=dict)

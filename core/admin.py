from django.contrib import admin
from core.webhooks import WebhookSubscription, WebhookEvent
from core.outbox import OutboxMessage


@admin.register(WebhookSubscription)
class WebhookSubscriptionAdmin(admin.ModelAdmin):
    list_display = ['url', 'event_types_display', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['url', 'description']
    readonly_fields = ['created_at', 'updated_at']

    def event_types_display(self, obj):
        return ', '.join(obj.event_types)
    event_types_display.short_description = 'Event Types'


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = ['event_type', 'attempts', 'is_delivered', 'response_status', 'created_at']
    list_filter = ['event_type', 'is_delivered', 'created_at']
    search_fields = ['event_type']
    readonly_fields = ['created_at', 'last_attempt_at']


@admin.register(OutboxMessage)
class OutboxMessageAdmin(admin.ModelAdmin):
    list_display = ['message_type', 'event_type', 'is_processed', 'retry_count', 'scheduled_at', 'created_at']
    list_filter = ['message_type', 'event_type', 'is_processed']
    search_fields = ['event_type']
    readonly_fields = ['created_at', 'processed_at']

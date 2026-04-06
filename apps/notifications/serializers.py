from rest_framework import serializers
from .models import Notification, NotificationPreference


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ('id', 'user', 'type', 'title', 'message', 'data', 'is_read', 'read_at', 'created_at')
        read_only_fields = ('id', 'user', 'read_at', 'created_at')


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = ('id', 'email_enabled', 'in_app_enabled', 'preferences', 'updated_at')
        read_only_fields = ('id', 'updated_at')

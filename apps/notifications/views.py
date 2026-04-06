from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Notification, NotificationPreference
from .serializers import NotificationSerializer, NotificationPreferenceSerializer
from core.responses import success_response, error_response


class NotificationService:
    @staticmethod
    def create(user, notification_type, title, message, data=None):
        notification = Notification.objects.create(
            user=user,
            type=notification_type,
            title=title,
            message=message,
            data=data or {},
        )
        try:
            prefs = user.notification_preferences
            if prefs.email_enabled:
                from core.utils import send_email
                send_email(user.email, title, 'notification', {'title': title, 'message': message})
        except NotificationPreference.DoesNotExist:
            pass
        return notification


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifications = Notification.objects.filter(user=request.user)
        serializer = NotificationSerializer(notifications, many=True)
        return success_response(data=serializer.data)


class NotificationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, notification_id):
        try:
            notification = Notification.objects.get(id=notification_id, user=request.user)
            return success_response(data=NotificationSerializer(notification).data)
        except Notification.DoesNotExist:
            return error_response(message='Notification not found.', status_code=status.HTTP_404_NOT_FOUND)


class NotificationMarkReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, notification_id):
        try:
            notification = Notification.objects.get(id=notification_id, user=request.user)
            notification.is_read = True
            from django.utils import timezone
            notification.read_at = timezone.now()
            notification.save(update_fields=['is_read', 'read_at'])
            return success_response(data=NotificationSerializer(notification).data, message='Notification marked as read.')
        except Notification.DoesNotExist:
            return error_response(message='Notification not found.', status_code=status.HTTP_404_NOT_FOUND)


class NotificationMarkAllReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        count = Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        from django.utils import timezone
        Notification.objects.filter(user=request.user, is_read=True, read_at__isnull=True).update(read_at=timezone.now())
        return success_response(message=f'{count} notifications marked as read.', data={'count': count})


class NotificationUnreadCountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return success_response(data={'unread_count': count})


class NotificationPreferenceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prefs, _ = NotificationPreference.objects.get_or_create(user=request.user)
        return success_response(data=NotificationPreferenceSerializer(prefs).data)

    def put(self, request):
        prefs, _ = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = NotificationPreferenceSerializer(prefs, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        prefs = serializer.save()
        return success_response(data=NotificationPreferenceSerializer(prefs).data, message='Preferences updated.')

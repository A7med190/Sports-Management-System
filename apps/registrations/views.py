import csv
import io
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from django.contrib.auth import get_user_model
from .models import Registration
from .serializers import RegistrationSerializer, RegistrationCreateSerializer
from core.responses import success_response, error_response
from core.permissions import IsOrganizer, IsEventOrganizer, IsAdmin

User = get_user_model()


class RegistrationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        registrations = Registration.objects.select_related('event', 'user', 'team', 'category')

        if request.user.role == 'ADMIN':
            pass
        elif request.user.role == 'ORGANIZER':
            registrations = registrations.filter(event__organizer=request.user)
        else:
            registrations = registrations.filter(user=request.user) | registrations.filter(team__coach=request.user)

        event = request.query_params.get('event')
        if event:
            registrations = registrations.filter(event_id=int(event))

        status_filter = request.query_params.get('status')
        if status_filter:
            registrations = registrations.filter(status=status_filter)

        payment_status = request.query_params.get('payment_status')
        if payment_status:
            registrations = registrations.filter(payment_status=payment_status)

        serializer = RegistrationSerializer(registrations, many=True)
        return success_response(data=serializer.data)


class RegistrationCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = RegistrationCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        registration = serializer.save()
        return success_response(data=RegistrationSerializer(registration).data, message='Registration submitted.', status_code=status.HTTP_201_CREATED)


class TeamRegistrationCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            from apps.teams.models import Team
            team = Team.objects.get(id=request.data.get('team_id'))
            if team.coach != request.user and request.user.role != 'ADMIN':
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
        except Team.DoesNotExist:
            return error_response(message='Team not found.', status_code=status.HTTP_404_NOT_FOUND)

        from apps.events.models import Event
        try:
            event = Event.objects.get(id=request.data.get('event_id'))
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)

        if not event.can_register():
            return error_response(message='Registration is not open for this event.')
        if event.is_full():
            return error_response(message='Event is full.')
        if Registration.objects.filter(event=event, team=team).exists():
            return error_response(message='Team is already registered.')

        category_id = request.data.get('category_id')
        category = None
        if category_id:
            from apps.events.models import Category
            try:
                category = Category.objects.get(id=category_id)
            except Category.DoesNotExist:
                return error_response(message='Category not found.')

        status_val = 'WAITLISTED' if event.is_full() else 'PENDING'
        registration = Registration.objects.create(
            event=event,
            team=team,
            category=category,
            status=status_val,
            payment_status='UNPAID',
        )
        return success_response(data=RegistrationSerializer(registration).data, message='Team registration submitted.', status_code=status.HTTP_201_CREATED)


class RegistrationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, registration_id):
        try:
            registration = Registration.objects.select_related('event', 'user', 'team', 'category').get(id=registration_id)
            if request.user.role != 'ADMIN':
                if registration.user and registration.user != request.user:
                    if registration.team and registration.team.coach != request.user:
                        if registration.event.organizer != request.user:
                            return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            return success_response(data=RegistrationSerializer(registration).data)
        except Registration.DoesNotExist:
            return error_response(message='Registration not found.', status_code=status.HTTP_404_NOT_FOUND)


class RegistrationUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, registration_id):
        try:
            registration = Registration.objects.get(id=registration_id)
            if request.user.role != 'ADMIN' and registration.event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            serializer = RegistrationSerializer(registration, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            registration = serializer.save()
            return success_response(data=RegistrationSerializer(registration).data, message='Registration updated.')
        except Registration.DoesNotExist:
            return error_response(message='Registration not found.', status_code=status.HTTP_404_NOT_FOUND)


class RegistrationApproveView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request, registration_id):
        from django.db import transaction
        try:
            with transaction.atomic():
                registration = Registration.objects.select_related('event').select_for_update().get(id=registration_id)
                if request.user.role != 'ADMIN' and registration.event.organizer != request.user:
                    return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
                if registration.status != 'PENDING':
                    return error_response(message='Only pending registrations can be approved.')
                if registration.event.current_participants >= registration.event.max_participants:
                    return error_response(message='Event is full.', status_code=status.HTTP_400_BAD_REQUEST)
                registration.status = 'APPROVED'
                registration.save(update_fields=['status'])
                return success_response(data=RegistrationSerializer(registration).data, message='Registration approved.')
        except Registration.DoesNotExist:
            return error_response(message='Registration not found.', status_code=status.HTTP_404_NOT_FOUND)


class RegistrationRejectView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request, registration_id):
        try:
            registration = Registration.objects.select_related('event').get(id=registration_id)
            if request.user.role != 'ADMIN' and registration.event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            if registration.status != 'PENDING':
                return error_response(message='Only pending registrations can be rejected.')
            registration.status = 'REJECTED'
            registration.notes = request.data.get('reason', '')
            registration.save(update_fields=['status', 'notes'])
            return success_response(data=RegistrationSerializer(registration).data, message='Registration rejected.')
        except Registration.DoesNotExist:
            return error_response(message='Registration not found.', status_code=status.HTTP_404_NOT_FOUND)


class RegistrationCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, registration_id):
        try:
            registration = Registration.objects.get(id=registration_id)
            can_cancel = (
                request.user.role == 'ADMIN' or
                registration.event.organizer == request.user or
                registration.user == request.user or
                (registration.team and registration.team.coach == request.user)
            )
            if not can_cancel:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            registration.status = 'CANCELLED'
            registration.cancellation_reason = request.data.get('reason', '')
            registration.cancelled_at = timezone.now()
            registration.save(update_fields=['status', 'cancellation_reason', 'cancelled_at'])
            return success_response(data=RegistrationSerializer(registration).data, message='Registration cancelled.')
        except Registration.DoesNotExist:
            return error_response(message='Registration not found.', status_code=status.HTTP_404_NOT_FOUND)


class RegistrationBulkApproveView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return error_response(message='No registration IDs provided.')
        count = Registration.objects.filter(id__in=ids, status='PENDING').update(status='APPROVED')
        return success_response(message=f'{count} registrations approved.', data={'approved_count': count})


class RegistrationBulkRejectView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request):
        ids = request.data.get('ids', [])
        reason = request.data.get('reason', '')
        if not ids:
            return error_response(message='No registration IDs provided.')
        count = Registration.objects.filter(id__in=ids, status='PENDING').update(status='REJECTED', notes=reason)
        return success_response(message=f'{count} registrations rejected.', data={'rejected_count': count})


class RegistrationExportView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def get(self, request, event_id):
        from apps.events.models import Event
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)

        registrations = Registration.objects.filter(event=event).select_related('user', 'team', 'category')
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['ID', 'User', 'Team', 'Category', 'Status', 'Payment', 'Registered At'])
        for r in registrations:
            writer.writerow([
                r.id,
                r.user.email if r.user else '',
                r.team.name if r.team else '',
                r.category.name if r.category else '',
                r.status,
                r.payment_status,
                r.registered_at,
            ])

        response = Response(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="registrations_{event.slug}.csv"'
        return response

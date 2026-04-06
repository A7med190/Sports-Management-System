from django.db import models
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from .models import Event, EventImage, Category
from .serializers import (
    EventListSerializer, EventDetailSerializer, EventCreateSerializer,
    EventUpdateSerializer, EventImageSerializer, CategorySerializer,
)
from core.responses import success_response, error_response
from core.permissions import IsOrganizer, IsOwnerOrAdmin, IsAdminOrReadOnly


class EventListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        events = Event.objects.select_related('sport', 'venue', 'organizer').prefetch_related('gallery')

        if not request.user.is_authenticated or request.user.role not in ('ADMIN', 'ORGANIZER'):
            events = events.filter(is_public=True, status__in=['PUBLISHED', 'REGISTRATION_OPEN', 'REGISTRATION_CLOSED', 'ONGOING'])

        sport = request.query_params.get('sport')
        if sport:
            events = events.filter(sport_id=int(sport))

        venue = request.query_params.get('venue')
        if venue:
            events = events.filter(venue_id=int(venue))

        status_filter = request.query_params.get('status')
        if status_filter:
            events = events.filter(status=status_filter)

        organizer = request.query_params.get('organizer')
        if organizer:
            events = events.filter(organizer_id=int(organizer))

        start_after = request.query_params.get('start_after')
        if start_after:
            events = events.filter(start_date__gte=start_after)

        start_before = request.query_params.get('start_before')
        if start_before:
            events = events.filter(start_date__lte=start_before)

        city = request.query_params.get('city')
        if city:
            events = events.filter(venue__city__icontains=city)

        search = request.query_params.get('search')
        if search:
            events = events.filter(name__icontains=search)

        ordering = request.query_params.get('ordering', '-start_date')
        if ordering == 'name':
            events = events.order_by('name')
        elif ordering == '-name':
            events = events.order_by('-name')
        elif ordering == 'start_date':
            events = events.order_by('start_date')
        elif ordering == '-created_at':
            events = events.order_by('-created_at')
        else:
            events = events.order_by('-start_date')

        serializer = EventListSerializer(events, many=True)
        return success_response(data=serializer.data)


class EventCreateView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request):
        serializer = EventCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        event = serializer.save()
        return success_response(data=EventDetailSerializer(event).data, message='Event created successfully.', status_code=status.HTTP_201_CREATED)


class EventDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, event_id):
        try:
            event = Event.objects.select_related('sport', 'venue', 'organizer').prefetch_related('gallery').get(id=event_id)
            if not event.is_public and (not request.user.is_authenticated or (request.user != event.organizer and request.user.role != 'ADMIN')):
                return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)
            serializer = EventDetailSerializer(event)
            return success_response(data=serializer.data)
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)


class EventUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            serializer = EventUpdateSerializer(event, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            event = serializer.save()
            return success_response(data=EventDetailSerializer(event).data, message='Event updated successfully.')
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)


class EventDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            event.delete()
            return success_response(message='Event deleted successfully.')
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)


class EventPublishView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            event.transition_to('PUBLISHED')
            return success_response(data=EventDetailSerializer(event).data, message='Event published.')
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return error_response(message=str(e))


class EventOpenRegistrationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            event.transition_to('REGISTRATION_OPEN')
            return success_response(data=EventDetailSerializer(event).data, message='Registration opened.')
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return error_response(message=str(e))


class EventCloseRegistrationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            event.transition_to('REGISTRATION_CLOSED')
            return success_response(data=EventDetailSerializer(event).data, message='Registration closed.')
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return error_response(message=str(e))


class EventStartView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            event.transition_to('ONGOING')
            return success_response(data=EventDetailSerializer(event).data, message='Event started.')
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return error_response(message=str(e))


class EventCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            event.transition_to('COMPLETED')
            return success_response(data=EventDetailSerializer(event).data, message='Event completed.')
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return error_response(message=str(e))


class EventCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            event.transition_to('CANCELLED')
            return success_response(data=EventDetailSerializer(event).data, message='Event cancelled.')
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return error_response(message=str(e))


class EventGalleryUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            images = request.FILES.getlist('images')
            if not images:
                return error_response(message='No images provided.')
            captions = request.data.getlist('captions', [''] * len(images))
            created = []
            for img, caption in zip(images, captions):
                ei = EventImage.objects.create(event=event, image=img, caption=caption)
                created.append(ei)
            serializer = EventImageSerializer(created, many=True)
            return success_response(data=serializer.data, message=f'{len(created)} images uploaded.', status_code=status.HTTP_201_CREATED)
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)


class EventStatisticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)

            from apps.registrations.models import Registration
            total_registrations = Registration.objects.filter(event=event).count()
            approved = Registration.objects.filter(event=event, status='APPROVED').count()
            pending = Registration.objects.filter(event=event, status='PENDING').count()
            total_revenue = Registration.objects.filter(event=event, payment_status='PAID').aggregate(
                total=models.Sum('event__entry_fee')
            )

            from apps.matches.models import Match
            total_matches = Match.objects.filter(event=event).count()
            completed_matches = Match.objects.filter(event=event, status='COMPLETED').count()

            return success_response(data={
                'total_registrations': total_registrations,
                'approved': approved,
                'pending': pending,
                'total_matches': total_matches,
                'completed_matches': completed_matches,
                'revenue': float(total_revenue['total'] or 0),
            })
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)


class EventRegistrantsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, event_id):
        try:
            event = Event.objects.get(id=event_id)
            if request.user.role != 'ADMIN' and event.organizer != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)

            from apps.registrations.models import Registration
            registrations = Registration.objects.filter(event=event).select_related('user', 'team')
            data = []
            for r in registrations:
                data.append({
                    'id': r.id,
                    'user': r.user.email if r.user else None,
                    'team': r.team.name if r.team else None,
                    'status': r.status,
                    'payment_status': r.payment_status,
                    'registered_at': r.registered_at,
                })
            return success_response(data=data)
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)


class CategoryListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        categories = Category.objects.filter(is_active=True).select_related('sport')
        sport = request.query_params.get('sport')
        if sport:
            categories = categories.filter(sport_id=int(sport))
        serializer = CategorySerializer(categories, many=True)
        return success_response(data=serializer.data)


class CategoryCreateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]

    def post(self, request):
        serializer = CategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = serializer.save()
        return success_response(data=CategorySerializer(category).data, message='Category created.', status_code=status.HTTP_201_CREATED)


class CategoryDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, category_id):
        try:
            category = Category.objects.get(id=category_id)
            return success_response(data=CategorySerializer(category).data)
        except Category.DoesNotExist:
            return error_response(message='Category not found.', status_code=status.HTTP_404_NOT_FOUND)


class CategoryUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]

    def put(self, request, category_id):
        try:
            category = Category.objects.get(id=category_id)
            serializer = CategorySerializer(category, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            category = serializer.save()
            return success_response(data=CategorySerializer(category).data, message='Category updated.')
        except Category.DoesNotExist:
            return error_response(message='Category not found.', status_code=status.HTTP_404_NOT_FOUND)

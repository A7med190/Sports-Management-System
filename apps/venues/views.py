import math
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from .models import Venue, VenueImage
from .serializers import VenueSerializer, VenueImageSerializer
from core.responses import success_response, error_response
from core.permissions import IsAdmin, IsOrganizerOrAdmin, IsOwnerOrAdmin


class VenueListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        venues = Venue.objects.filter(is_active=True).select_related('created_by').prefetch_related('images')

        city = request.query_params.get('city')
        if city:
            venues = venues.filter(city__icontains=city)

        country = request.query_params.get('country')
        if country:
            venues = venues.filter(country__icontains=country)

        min_capacity = request.query_params.get('min_capacity')
        if min_capacity:
            venues = venues.filter(capacity__gte=int(min_capacity))

        lat = request.query_params.get('lat')
        lng = request.query_params.get('lng')
        radius = request.query_params.get('radius', 50)
        if lat and lng:
            lat, lng, radius = float(lat), float(lng), float(radius)
            nearby = []
            for v in venues:
                if v.latitude and v.longitude:
                    d = math.sqrt((float(v.latitude) - lat) ** 2 + (float(v.longitude) - lng) ** 2) * 111
                    if d <= radius:
                        v.distance = round(d, 2)
                        nearby.append(v)
            venues = sorted(nearby, key=lambda x: x.distance)

        search = request.query_params.get('search')
        if search:
            venues = venues.filter(name__icontains=search)

        ordering = request.query_params.get('ordering', 'name')
        if ordering == 'capacity':
            venues = sorted(venues, key=lambda x: x.capacity, reverse=True)
        elif ordering == '-capacity':
            venues = sorted(venues, key=lambda x: x.capacity)

        serializer = VenueSerializer(venues, many=True)
        return success_response(data=serializer.data)


class VenueCreateView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizerOrAdmin]

    def post(self, request):
        serializer = VenueSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        venue = serializer.save(created_by=request.user)
        return success_response(data=VenueSerializer(venue).data, message='Venue created successfully.', status_code=status.HTTP_201_CREATED)


class VenueDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, venue_id):
        try:
            venue = Venue.objects.select_related('created_by').prefetch_related('images').get(id=venue_id)
            serializer = VenueSerializer(venue)
            return success_response(data=serializer.data)
        except Venue.DoesNotExist:
            return error_response(message='Venue not found.', status_code=status.HTTP_404_NOT_FOUND)


class VenueUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, venue_id):
        try:
            venue = Venue.objects.get(id=venue_id)
            if request.user.role != 'ADMIN' and venue.created_by != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            serializer = VenueSerializer(venue, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            venue = serializer.save()
            return success_response(data=VenueSerializer(venue).data, message='Venue updated successfully.')
        except Venue.DoesNotExist:
            return error_response(message='Venue not found.', status_code=status.HTTP_404_NOT_FOUND)


class VenueDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, venue_id):
        try:
            venue = Venue.objects.get(id=venue_id)
            if request.user.role != 'ADMIN' and venue.created_by != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            venue.is_active = False
            venue.save(update_fields=['is_active'])
            return success_response(message='Venue deactivated successfully.')
        except Venue.DoesNotExist:
            return error_response(message='Venue not found.', status_code=status.HTTP_404_NOT_FOUND)


class VenueImageUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, venue_id):
        try:
            venue = Venue.objects.get(id=venue_id)
            if request.user.role != 'ADMIN' and venue.created_by != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            if 'image' not in request.FILES:
                return error_response(message='No image provided.')
            is_primary = request.data.get('is_primary', 'false').lower() == 'true'
            image = VenueImage.objects.create(venue=venue, image=request.FILES['image'], is_primary=is_primary)
            return success_response(data=VenueImageSerializer(image).data, message='Image uploaded.', status_code=status.HTTP_201_CREATED)
        except Venue.DoesNotExist:
            return error_response(message='Venue not found.', status_code=status.HTTP_404_NOT_FOUND)


class VenueImageDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, image_id):
        try:
            image = VenueImage.objects.get(id=image_id)
            if request.user.role != 'ADMIN' and image.venue.created_by != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            image.delete()
            return success_response(message='Image deleted.')
        except VenueImage.DoesNotExist:
            return error_response(message='Image not found.', status_code=status.HTTP_404_NOT_FOUND)

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from .models import Sport
from .serializers import SportSerializer
from core.responses import success_response, error_response
from core.permissions import IsAdminOrReadOnly


class SportListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        sports = Sport.objects.filter(is_active=True)
        search = request.query_params.get('search')
        if search:
            sports = sports.filter(name__icontains=search)

        category = request.query_params.get('category')
        if category:
            sports = sports.filter(category=category)

        serializer = SportSerializer(sports, many=True)
        return success_response(data=serializer.data)


class SportCreateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]

    def post(self, request):
        serializer = SportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sport = serializer.save()
        return success_response(data=SportSerializer(sport).data, message='Sport created successfully.', status_code=status.HTTP_201_CREATED)


class SportDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, sport_id):
        try:
            sport = Sport.objects.get(id=sport_id)
            serializer = SportSerializer(sport)
            return success_response(data=serializer.data)
        except Sport.DoesNotExist:
            return error_response(message='Sport not found.', status_code=status.HTTP_404_NOT_FOUND)


class SportUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]

    def put(self, request, sport_id):
        try:
            sport = Sport.objects.get(id=sport_id)
            serializer = SportSerializer(sport, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            sport = serializer.save()
            return success_response(data=SportSerializer(sport).data, message='Sport updated successfully.')
        except Sport.DoesNotExist:
            return error_response(message='Sport not found.', status_code=status.HTTP_404_NOT_FOUND)


class SportDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]

    def delete(self, request, sport_id):
        try:
            sport = Sport.objects.get(id=sport_id)
            sport.is_active = False
            sport.save(update_fields=['is_active'])
            return success_response(message='Sport deactivated successfully.')
        except Sport.DoesNotExist:
            return error_response(message='Sport not found.', status_code=status.HTTP_404_NOT_FOUND)

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from django.contrib.auth import get_user_model
from .models import Team, TeamMember
from .serializers import (
    TeamSerializer, TeamDetailSerializer, TeamCreateSerializer,
    TeamMemberSerializer, TeamMemberAddSerializer,
)
from core.responses import success_response, error_response
from core.permissions import IsOwnerOrAdmin

User = get_user_model()


class TeamListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        teams = Team.objects.filter(is_active=True).select_related('sport', 'coach', 'created_by')

        sport = request.query_params.get('sport')
        if sport:
            teams = teams.filter(sport_id=int(sport))

        coach = request.query_params.get('coach')
        if coach:
            teams = teams.filter(coach_id=int(coach))

        search = request.query_params.get('search')
        if search:
            teams = teams.filter(name__icontains=search)

        serializer = TeamSerializer(teams, many=True)
        return success_response(data=serializer.data)


class TeamCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TeamCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        team = serializer.save()
        return success_response(data=TeamSerializer(team).data, message='Team created.', status_code=status.HTTP_201_CREATED)


class TeamDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, team_id):
        try:
            team = Team.objects.select_related('sport', 'coach').prefetch_related('members__user').get(id=team_id)
            serializer = TeamDetailSerializer(team)
            return success_response(data=serializer.data)
        except Team.DoesNotExist:
            return error_response(message='Team not found.', status_code=status.HTTP_404_NOT_FOUND)


class TeamUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, team_id):
        try:
            team = Team.objects.get(id=team_id)
            if request.user.role != 'ADMIN' and team.created_by != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            serializer = TeamCreateSerializer(team, data=request.data, partial=True, context={'request': request})
            serializer.is_valid(raise_exception=True)
            team = serializer.save()
            return success_response(data=TeamSerializer(team).data, message='Team updated.')
        except Team.DoesNotExist:
            return error_response(message='Team not found.', status_code=status.HTTP_404_NOT_FOUND)


class TeamDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, team_id):
        try:
            team = Team.objects.get(id=team_id)
            if request.user.role != 'ADMIN' and team.created_by != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)
            team.is_active = False
            team.save(update_fields=['is_active'])
            return success_response(message='Team deactivated.')
        except Team.DoesNotExist:
            return error_response(message='Team not found.', status_code=status.HTTP_404_NOT_FOUND)


class TeamMemberListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, team_id):
        try:
            members = TeamMember.objects.filter(team_id=team_id, is_active=True).select_related('user')
            serializer = TeamMemberSerializer(members, many=True)
            return success_response(data=serializer.data)
        except Team.DoesNotExist:
            return error_response(message='Team not found.', status_code=status.HTTP_404_NOT_FOUND)


class TeamMemberAddView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, team_id):
        try:
            team = Team.objects.get(id=team_id)
            if request.user.role != 'ADMIN' and team.created_by != request.user and team.coach != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)

            serializer = TeamMemberAddSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            user = User.objects.get(id=serializer.validated_data['user_id'])
            if TeamMember.objects.filter(team=team, user=user, is_active=True).exists():
                return error_response(message='User is already a member of this team.')

            member = TeamMember.objects.create(
                team=team,
                user=user,
                role=serializer.validated_data['role'],
                jersey_number=serializer.validated_data.get('jersey_number'),
            )
            return success_response(data=TeamMemberSerializer(member).data, message='Member added.', status_code=status.HTTP_201_CREATED)
        except Team.DoesNotExist:
            return error_response(message='Team not found.', status_code=status.HTTP_404_NOT_FOUND)
        except User.DoesNotExist:
            return error_response(message='User not found.', status_code=status.HTTP_404_NOT_FOUND)


class TeamMemberRemoveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, team_id, member_id):
        try:
            team = Team.objects.get(id=team_id)
            if request.user.role != 'ADMIN' and team.created_by != request.user and team.coach != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)

            member = TeamMember.objects.get(id=member_id, team=team)
            member.is_active = False
            member.save(update_fields=['is_active'])
            return success_response(message='Member removed.')
        except Team.DoesNotExist:
            return error_response(message='Team not found.', status_code=status.HTTP_404_NOT_FOUND)
        except TeamMember.DoesNotExist:
            return error_response(message='Member not found.', status_code=status.HTTP_404_NOT_FOUND)


class TeamMemberUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, team_id, member_id):
        try:
            team = Team.objects.get(id=team_id)
            if request.user.role != 'ADMIN' and team.created_by != request.user and team.coach != request.user:
                return error_response(message='Permission denied.', status_code=status.HTTP_403_FORBIDDEN)

            member = TeamMember.objects.get(id=member_id, team=team)
            role = request.data.get('role')
            jersey_number = request.data.get('jersey_number')
            if role:
                member.role = role
            if jersey_number is not None:
                member.jersey_number = jersey_number
            member.save()
            return success_response(data=TeamMemberSerializer(member).data, message='Member updated.')
        except Team.DoesNotExist:
            return error_response(message='Team not found.', status_code=status.HTTP_404_NOT_FOUND)
        except TeamMember.DoesNotExist:
            return error_response(message='Member not found.', status_code=status.HTTP_404_NOT_FOUND)

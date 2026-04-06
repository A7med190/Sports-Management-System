from django.db.models import Count, Sum, F, Q, FloatField
from django.db.models.functions import Cast
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from .models import Result, ResultDispute
from .serializers import ResultSerializer, ResultCreateSerializer, ResultDisputeSerializer
from core.responses import success_response, error_response
from core.permissions import IsOfficial, IsOrganizer


class ResultCreateView(APIView):
    permission_classes = [IsAuthenticated, IsOfficial]

    def post(self, request):
        serializer = ResultCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        return success_response(data=ResultSerializer(result).data, message='Result submitted.', status_code=status.HTTP_201_CREATED)


class ResultDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, result_id):
        try:
            result = Result.objects.select_related('match', 'winner', 'winner_team', 'verified_by').get(id=result_id)
            return success_response(data=ResultSerializer(result).data)
        except Result.DoesNotExist:
            return error_response(message='Result not found.', status_code=status.HTTP_404_NOT_FOUND)


class ResultUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsOfficial]

    def put(self, request, result_id):
        try:
            result = Result.objects.get(id=result_id)
            serializer = ResultCreateSerializer(result, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            result = serializer.save()
            return success_response(data=ResultSerializer(result).data, message='Result updated.')
        except Result.DoesNotExist:
            return error_response(message='Result not found.', status_code=status.HTTP_404_NOT_FOUND)


class ResultVerifyView(APIView):
    permission_classes = [IsAuthenticated, IsOfficial]

    def post(self, request, result_id):
        try:
            result = Result.objects.get(id=result_id)
            result.is_verified = True
            result.verified_by = request.user
            from django.utils import timezone
            result.verified_at = timezone.now()
            result.save(update_fields=['is_verified', 'verified_by', 'verified_at'])
            return success_response(data=ResultSerializer(result).data, message='Result verified.')
        except Result.DoesNotExist:
            return error_response(message='Result not found.', status_code=status.HTTP_404_NOT_FOUND)


class ResultDisputeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, result_id):
        try:
            result = Result.objects.get(id=result_id)
            reason = request.data.get('reason')
            if not reason:
                return error_response(message='Reason is required.')
            dispute = ResultDispute.objects.create(
                result=result,
                team_id=request.data.get('team_id'),
                user=request.user,
                reason=reason,
            )
            return success_response(data=ResultDisputeSerializer(dispute).data, message='Dispute submitted.', status_code=status.HTTP_201_CREATED)
        except Result.DoesNotExist:
            return error_response(message='Result not found.', status_code=status.HTTP_404_NOT_FOUND)


class LeaderboardView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        event_id = request.query_params.get('event_id')
        category_id = request.query_params.get('category_id')

        if not event_id:
            return error_response(message='event_id is required.')

        from apps.matches.models import Match
        from apps.teams.models import Team

        matches = Match.objects.filter(event_id=int(event_id), status='COMPLETED')
        if category_id:
            matches = matches.filter(category_id=int(category_id))

        team_stats = {}
        for m in matches:
            for team_field, opponent_field in [('team_a', 'team_b'), ('team_b', 'team_a')]:
                team = getattr(m, team_field)
                if not team:
                    continue
                if team.id not in team_stats:
                    team_stats[team.id] = {'id': team.id, 'name': team.name, 'played': 0, 'wins': 0, 'losses': 0, 'draws': 0, 'points': 0}
                team_stats[team.id]['played'] += 1

                winner_team = m.winner_team
                if winner_team:
                    if winner_team.id == team.id:
                        team_stats[team.id]['wins'] += 1
                        team_stats[team.id]['points'] += 3
                    else:
                        team_stats[team.id]['losses'] += 1
                else:
                    team_stats[team.id]['draws'] += 1
                    team_stats[team.id]['points'] += 1

        leaderboard = sorted(team_stats.values(), key=lambda x: (-x['points'], -x['wins'], x['name']))
        return success_response(data=leaderboard)


class TeamStandingsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, event_id):
        from apps.events.models import Category
        categories = Category.objects.filter(is_active=True)
        standings = {}
        for cat in categories:
            req = type('Request', (), {'query_params': {'event_id': event_id, 'category_id': cat.id}})()
            lb = LeaderboardView()
            lb.request = req
            response = lb.get(req)
            if response.data.get('success'):
                standings[cat.name] = response.data['data']
        return success_response(data=standings)


class AthleteStatsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        user_id = request.query_params.get('user_id')
        if not user_id:
            return error_response(message='user_id is required.')

        from apps.matches.models import Match
        matches_as_a = Match.objects.filter(participant_a_id=int(user_id), status='COMPLETED').count()
        matches_as_b = Match.objects.filter(participant_b_id=int(user_id), status='COMPLETED').count()
        wins = Match.objects.filter(winner_id=int(user_id)).count()

        return success_response(data={
            'user_id': int(user_id),
            'total_matches': matches_as_a + matches_as_b,
            'wins': wins,
            'losses': (matches_as_a + matches_as_b) - wins,
            'win_rate': round(wins / (matches_as_a + matches_as_b) * 100, 2) if (matches_as_a + matches_as_b) > 0 else 0,
        })


class EventSummaryView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, event_id):
        from apps.events.models import Event
        from apps.registrations.models import Registration
        try:
            event = Event.objects.get(id=event_id)
            total_registrations = Registration.objects.filter(event=event).count()
            approved = Registration.objects.filter(event=event, status='APPROVED').count()

            from apps.matches.models import Match
            total_matches = Match.objects.filter(event=event).count()
            completed = Match.objects.filter(event=event, status='COMPLETED').count()

            results = Result.objects.filter(match__event=event, is_verified=True).count()

            return success_response(data={
                'event': event.name,
                'total_registrations': total_registrations,
                'approved_registrations': approved,
                'total_matches': total_matches,
                'completed_matches': completed,
                'verified_results': results,
            })
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)

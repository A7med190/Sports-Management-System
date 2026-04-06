from datetime import timedelta
from itertools import combinations
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from .models import Match, Bracket
from .serializers import MatchSerializer, MatchCreateSerializer, BracketSerializer
from core.responses import success_response, error_response
from core.permissions import IsOrganizer, IsOfficial


class MatchListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        matches = Match.objects.select_related('event', 'category', 'team_a', 'team_b', 'participant_a', 'participant_b', 'venue')

        event = request.query_params.get('event')
        if event:
            matches = matches.filter(event_id=int(event))

        category = request.query_params.get('category')
        if category:
            matches = matches.filter(category_id=int(category))

        status_filter = request.query_params.get('status')
        if status_filter:
            matches = matches.filter(status=status_filter)

        round_num = request.query_params.get('round')
        if round_num:
            matches = matches.filter(round_number=int(round_num))

        team = request.query_params.get('team')
        if team:
            matches = matches.filter(team_a_id=int(team)) | matches.filter(team_b_id=int(team))

        serializer = MatchSerializer(matches, many=True)
        return success_response(data=serializer.data)


class MatchCreateView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request):
        serializer = MatchCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        match = serializer.save()
        return success_response(data=MatchSerializer(match).data, message='Match created.', status_code=status.HTTP_201_CREATED)


class MatchDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, match_id):
        try:
            match = Match.objects.select_related('event', 'category', 'team_a', 'team_b', 'venue').get(id=match_id)
            return success_response(data=MatchSerializer(match).data)
        except Match.DoesNotExist:
            return error_response(message='Match not found.', status_code=status.HTTP_404_NOT_FOUND)


class MatchUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def put(self, request, match_id):
        try:
            match = Match.objects.get(id=match_id)
            serializer = MatchCreateSerializer(match, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            match = serializer.save()
            return success_response(data=MatchSerializer(match).data, message='Match updated.')
        except Match.DoesNotExist:
            return error_response(message='Match not found.', status_code=status.HTTP_404_NOT_FOUND)


class MatchDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def delete(self, request, match_id):
        try:
            match = Match.objects.get(id=match_id)
            match.delete()
            return success_response(message='Match deleted.')
        except Match.DoesNotExist:
            return error_response(message='Match not found.', status_code=status.HTTP_404_NOT_FOUND)


class MatchStartView(APIView):
    permission_classes = [IsAuthenticated, IsOfficial]

    def post(self, request, match_id):
        try:
            match = Match.objects.get(id=match_id)
            match.transition_to('IN_PROGRESS')
            return success_response(data=MatchSerializer(match).data, message='Match started.')
        except Match.DoesNotExist:
            return error_response(message='Match not found.', status_code=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return error_response(message=str(e))


class MatchCompleteView(APIView):
    permission_classes = [IsAuthenticated, IsOfficial]

    def post(self, request, match_id):
        try:
            match = Match.objects.get(id=match_id)
            match.transition_to('COMPLETED')
            return success_response(data=MatchSerializer(match).data, message='Match completed.')
        except Match.DoesNotExist:
            return error_response(message='Match not found.', status_code=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return error_response(message=str(e))


class MatchPostponeView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request, match_id):
        try:
            match = Match.objects.get(id=match_id)
            match.transition_to('POSTPONED')
            new_time = request.data.get('new_scheduled_time')
            if new_time:
                match.scheduled_time = new_time
                match.transition_to('SCHEDULED')
            match.save(update_fields=['scheduled_time', 'status', 'updated_at'])
            return success_response(data=MatchSerializer(match).data, message='Match postponed.')
        except Match.DoesNotExist:
            return error_response(message='Match not found.', status_code=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return error_response(message=str(e))


class MatchCancelView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request, match_id):
        try:
            match = Match.objects.get(id=match_id)
            match.transition_to('CANCELLED')
            return success_response(data=MatchSerializer(match).data, message='Match cancelled.')
        except Match.DoesNotExist:
            return error_response(message='Match not found.', status_code=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return error_response(message=str(e))


class BracketCreateView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request):
        serializer = BracketSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        bracket = serializer.save()
        return success_response(data=BracketSerializer(bracket).data, message='Bracket created.', status_code=status.HTTP_201_CREATED)


class BracketDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, bracket_id):
        try:
            bracket = Bracket.objects.get(id=bracket_id)
            return success_response(data=BracketSerializer(bracket).data)
        except Bracket.DoesNotExist:
            return error_response(message='Bracket not found.', status_code=status.HTTP_404_NOT_FOUND)


class BracketGenerateView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizer]

    def post(self, request, event_id):
        from apps.events.models import Event, Category
        from apps.registrations.models import Registration

        try:
            event = Event.objects.get(id=event_id)
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)

        bracket_type = request.data.get('type', 'SINGLE_ELIMINATION')
        category_id = request.data.get('category_id')

        try:
            category = Category.objects.get(id=category_id) if category_id else None
        except Category.DoesNotExist:
            return error_response(message='Category not found.', status_code=status.HTTP_404_NOT_FOUND)

        registrations = Registration.objects.filter(event=event, status='APPROVED')
        if category:
            registrations = registrations.filter(category=category)

        participants = []
        for r in registrations:
            if r.team:
                participants.append(('team', r.team_id))
            elif r.user:
                participants.append(('user', r.user_id))

        if len(participants) < 2:
            return error_response(message='Need at least 2 participants to generate bracket.')

        bracket, _ = Bracket.objects.get_or_create(
            event=event,
            category=category,
            defaults={'type': bracket_type, 'config': {'participants': len(participants)}}
        )

        Match.objects.filter(event=event, category=category).delete()

        if bracket_type == 'ROUND_ROBIN':
            Match.objects.bulk_create([
                Match(
                    event=event,
                    category=category,
                    team_a_id=p[1] if p[0] == 'team' else None,
                    team_b_id=p2[1] if p2[0] == 'team' else None,
                    participant_a_id=p[1] if p[0] == 'user' else None,
                    participant_b_id=p2[1] if p2[0] == 'user' else None,
                    scheduled_time=event.start_date + timedelta(hours=i),
                    round_number=1,
                    match_type='GROUP',
                )
                for i, (p, p2) in enumerate(combinations(participants, 2))
            ])
        elif bracket_type in ('SINGLE_ELIMINATION', 'DOUBLE_ELIMINATION'):
            round_num = 1
            current = participants[:]
            match_time = event.start_date
            while len(current) > 1:
                next_round = []
                for i in range(0, len(current), 2):
                    if i + 1 < len(current):
                        p, p2 = current[i], current[i + 1]
                        Match.objects.create(
                            event=event,
                            category=category,
                            team_a_id=p[1] if p[0] == 'team' else None,
                            team_b_id=p2[1] if p2[0] == 'team' else None,
                            participant_a_id=p[1] if p[0] == 'user' else None,
                            participant_b_id=p2[1] if p2[0] == 'user' else None,
                            scheduled_time=match_time,
                            round_number=round_num,
                            match_type='QUARTER_FINAL' if round_num == 1 else ('SEMI_FINAL' if round_num == 2 else 'FINAL'),
                        )
                        next_round.append(None)
                    else:
                        next_round.append(current[i])
                    match_time += timedelta(hours=1)
                current = next_round
                round_num += 1

        matches = Match.objects.filter(event=event, category=category)
        return success_response(
            data={'bracket_id': bracket.id, 'matches_created': matches.count()},
            message=f'Bracket generated with {matches.count()} matches.',
            status_code=status.HTTP_201_CREATED,
        )


class ScheduleView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, event_id):
        from apps.events.models import Event
        try:
            event = Event.objects.get(id=event_id)
        except Event.DoesNotExist:
            return error_response(message='Event not found.', status_code=status.HTTP_404_NOT_FOUND)

        matches = Match.objects.filter(event=event).select_related('team_a', 'team_b', 'venue').order_by('scheduled_time')
        schedule = {}
        for m in matches:
            date_key = m.scheduled_time.strftime('%Y-%m-%d')
            if date_key not in schedule:
                schedule[date_key] = {}
            round_key = f'Round {m.round_number}'
            if round_key not in schedule[date_key]:
                schedule[date_key][round_key] = []
            schedule[date_key][round_key].append(MatchSerializer(m).data)

        return success_response(data=schedule)

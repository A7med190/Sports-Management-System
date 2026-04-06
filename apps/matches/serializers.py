from rest_framework import serializers
from .models import Match, Bracket


class MatchSerializer(serializers.ModelSerializer):
    team_a_name = serializers.CharField(source='team_a.name', read_only=True)
    team_b_name = serializers.CharField(source='team_b.name', read_only=True)
    participant_a_email = serializers.CharField(source='participant_a.email', read_only=True)
    participant_b_email = serializers.CharField(source='participant_b.email', read_only=True)
    venue_name = serializers.CharField(source='venue.name', read_only=True)
    event_name = serializers.CharField(source='event.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Match
        fields = ('id', 'event', 'event_name', 'category', 'category_name', 'team_a', 'team_a_name', 'team_b', 'team_b_name', 'participant_a', 'participant_a_email', 'participant_b', 'participant_b_email', 'venue', 'venue_name', 'scheduled_time', 'round_number', 'group_name', 'match_type', 'status', 'winner', 'winner_team', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')


class MatchCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Match
        fields = ('event', 'category', 'team_a', 'team_b', 'participant_a', 'participant_b', 'venue', 'scheduled_time', 'round_number', 'group_name', 'match_type')


class BracketSerializer(serializers.ModelSerializer):
    matches = serializers.SerializerMethodField()

    class Meta:
        model = Bracket
        fields = ('id', 'event', 'category', 'type', 'config', 'matches', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_matches(self, obj):
        matches = obj.event.matches.filter(category=obj.category).order_by('round_number', 'scheduled_time')
        return MatchSerializer(matches, many=True).data

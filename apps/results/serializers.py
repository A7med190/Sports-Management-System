from rest_framework import serializers
from .models import Result, ResultDispute


class ResultSerializer(serializers.ModelSerializer):
    match_id = serializers.IntegerField(source='match.id', read_only=True)
    match_details = serializers.SerializerMethodField()
    winner_email = serializers.CharField(source='winner.email', read_only=True)
    winner_team_name = serializers.CharField(source='winner_team.name', read_only=True)
    verified_by_email = serializers.CharField(source='verified_by.email', read_only=True)

    class Meta:
        model = Result
        fields = ('id', 'match', 'match_id', 'match_details', 'score_a', 'score_b', 'winner', 'winner_email', 'winner_team', 'winner_team_name', 'statistics', 'details', 'verified_by', 'verified_by_email', 'verified_at', 'is_verified', 'created_at', 'updated_at')
        read_only_fields = ('id', 'verified_at', 'created_at', 'updated_at')

    def get_match_details(self, obj):
        return {
            'event': obj.match.event.name,
            'category': obj.match.category.name if obj.match.category else None,
            'match_type': obj.match.match_type,
        }


class ResultCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Result
        fields = ('match', 'score_a', 'score_b', 'winner', 'winner_team', 'statistics', 'details')

    def validate(self, attrs):
        match = attrs['match']
        if match.status != 'COMPLETED':
            raise serializers.ValidationError({'match': 'Match must be completed before submitting results.'})
        if Result.objects.filter(match=match).exists():
            raise serializers.ValidationError({'match': 'Result already exists for this match.'})
        return attrs


class ResultDisputeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResultDispute
        fields = ('id', 'result', 'team', 'user', 'reason', 'status', 'resolution', 'resolved_by', 'resolved_at', 'created_at')
        read_only_fields = ('id', 'status', 'resolution', 'resolved_by', 'resolved_at', 'created_at')

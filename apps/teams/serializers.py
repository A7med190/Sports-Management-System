from rest_framework import serializers
from .models import Team, TeamMember


class TeamMemberSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source='user.email', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = TeamMember
        fields = ('id', 'team', 'user', 'user_email', 'user_name', 'role', 'jersey_number', 'joined_at', 'is_active')
        read_only_fields = ('id', 'joined_at')


class TeamSerializer(serializers.ModelSerializer):
    coach_name = serializers.CharField(source='coach.username', read_only=True)
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = ('id', 'name', 'slug', 'sport', 'coach', 'coach_name', 'logo', 'description', 'founded_date', 'created_by', 'is_active', 'member_count', 'created_at', 'updated_at')
        read_only_fields = ('id', 'slug', 'created_at', 'updated_at')

    def get_member_count(self, obj):
        return obj.members.filter(is_active=True).count()


class TeamDetailSerializer(serializers.ModelSerializer):
    coach_name = serializers.CharField(source='coach.username', read_only=True)
    members = TeamMemberSerializer(many=True, read_only=True, source='members')

    class Meta:
        model = Team
        fields = ('id', 'name', 'slug', 'sport', 'coach', 'coach_name', 'logo', 'description', 'founded_date', 'created_by', 'is_active', 'members', 'created_at', 'updated_at')
        read_only_fields = ('id', 'slug', 'created_at', 'updated_at')


class TeamCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ('name', 'sport', 'coach', 'logo', 'description', 'founded_date')

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class TeamMemberAddSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    role = serializers.ChoiceField(choices=['CAPTAIN', 'PLAYER'], default='PLAYER')
    jersey_number = serializers.IntegerField(required=False, allow_null=True)

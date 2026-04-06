from rest_framework import serializers
from .models import Registration


class RegistrationSerializer(serializers.ModelSerializer):
    event_name = serializers.CharField(source='event.name', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    team_name = serializers.CharField(source='team.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Registration
        fields = ('id', 'event', 'event_name', 'user', 'user_email', 'team', 'team_name', 'category', 'category_name', 'status', 'payment_status', 'registered_at', 'cancelled_at', 'cancellation_reason', 'notes')
        read_only_fields = ('id', 'registered_at', 'cancelled_at')


class RegistrationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Registration
        fields = ('event', 'category', 'notes')

    def validate(self, attrs):
        request = self.context['request']
        event = attrs['event']

        if not event.can_register():
            raise serializers.ValidationError({'event': 'Registration is not open for this event.'})
        if event.is_full():
            raise serializers.ValidationError({'event': 'Event is full. You have been added to the waitlist.'})
        if Registration.objects.filter(event=event, user=request.user).exists():
            raise serializers.ValidationError({'event': 'You are already registered for this event.'})

        category = attrs.get('category')
        if category and category.sport != event.sport:
            raise serializers.ValidationError({'category': 'Category does not match event sport.'})

        attrs['user'] = request.user
        attrs['status'] = 'WAITLISTED' if event.is_full() else 'PENDING'
        attrs['payment_status'] = 'UNPAID'
        return attrs

    def create(self, validated_data):
        validated_data.pop('event')
        return Registration.objects.create(event=self.context['request'].data.get('event'), **validated_data)

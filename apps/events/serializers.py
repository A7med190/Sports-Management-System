from rest_framework import serializers
from .models import Event, EventImage, Category


class EventImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventImage
        fields = ('id', 'event', 'image', 'caption', 'created_at')
        read_only_fields = ('id', 'created_at')


class CategorySerializer(serializers.ModelSerializer):
    sport_name = serializers.CharField(source='sport.name', read_only=True)

    class Meta:
        model = Category
        fields = ('id', 'name', 'sport', 'sport_name', 'age_min', 'age_max', 'gender', 'weight_class', 'description', 'is_active', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')


class EventListSerializer(serializers.ModelSerializer):
    sport_name = serializers.CharField(source='sport.name', read_only=True)
    venue_name = serializers.CharField(source='venue.name', read_only=True)
    organizer_name = serializers.CharField(source='organizer.username', read_only=True)
    can_register = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = ('id', 'name', 'slug', 'sport', 'sport_name', 'venue', 'venue_name', 'organizer', 'organizer_name', 'banner', 'start_date', 'end_date', 'status', 'max_participants', 'current_participants', 'entry_fee', 'is_public', 'can_register', 'created_at')
        read_only_fields = ('id', 'slug', 'created_at')

    def get_can_register(self, obj):
        return obj.can_register()


class EventDetailSerializer(serializers.ModelSerializer):
    sport_name = serializers.CharField(source='sport.name', read_only=True)
    venue_name = serializers.CharField(source='venue.name', read_only=True)
    venue_details = serializers.SerializerMethodField()
    organizer_name = serializers.CharField(source='organizer.username', read_only=True)
    organizer_email = serializers.CharField(source='organizer.email', read_only=True)
    gallery = EventImageSerializer(many=True, read_only=True)
    can_register = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = ('id', 'name', 'slug', 'sport', 'sport_name', 'venue', 'venue_name', 'venue_details', 'organizer', 'organizer_name', 'organizer_email', 'description', 'banner', 'gallery', 'start_date', 'end_date', 'registration_start', 'registration_end', 'status', 'max_participants', 'current_participants', 'entry_fee', 'rules', 'prize_info', 'is_public', 'can_register', 'created_at', 'updated_at')
        read_only_fields = ('id', 'slug', 'current_participants', 'created_at', 'updated_at')

    def get_venue_details(self, obj):
        return {
            'name': obj.venue.name,
            'address': obj.venue.address,
            'city': obj.venue.city,
            'capacity': obj.venue.capacity,
        }

    def get_can_register(self, obj):
        return obj.can_register()


class EventCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ('name', 'sport', 'venue', 'description', 'banner', 'start_date', 'end_date', 'registration_start', 'registration_end', 'max_participants', 'entry_fee', 'rules', 'prize_info', 'is_public')

    def validate(self, attrs):
        if attrs['end_date'] <= attrs['start_date']:
            raise serializers.ValidationError({'end_date': 'End date must be after start date.'})
        if attrs['registration_end'] >= attrs['start_date']:
            raise serializers.ValidationError({'registration_end': 'Registration must close before event starts.'})
        return attrs

    def create(self, validated_data):
        validated_data['organizer'] = self.context['request'].user
        return super().create(validated_data)


class EventUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ('name', 'description', 'banner', 'start_date', 'end_date', 'registration_start', 'registration_end', 'max_participants', 'entry_fee', 'rules', 'prize_info', 'is_public')

    def validate(self, attrs):
        if 'end_date' in attrs and 'start_date' in attrs:
            if attrs['end_date'] <= attrs['start_date']:
                raise serializers.ValidationError({'end_date': 'End date must be after start date.'})
        elif 'end_date' in attrs and attrs['end_date'] <= self.instance.start_date:
            raise serializers.ValidationError({'end_date': 'End date must be after start date.'})
        elif 'start_date' in attrs and self.instance.end_date <= attrs['start_date']:
            raise serializers.ValidationError({'start_date': 'Start date must be before end date.'})
        return attrs

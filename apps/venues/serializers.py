from rest_framework import serializers
from .models import Venue, VenueImage


class VenueImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = VenueImage
        fields = ('id', 'venue', 'image', 'is_primary', 'created_at')
        read_only_fields = ('id', 'created_at')


class VenueSerializer(serializers.ModelSerializer):
    images = VenueImageSerializer(many=True, read_only=True)
    created_by_email = serializers.SerializerMethodField()

    class Meta:
        model = Venue
        fields = ('id', 'name', 'slug', 'address', 'city', 'state', 'country', 'postal_code', 'capacity', 'latitude', 'longitude', 'facilities', 'description', 'created_by', 'created_by_email', 'is_active', 'images', 'created_at', 'updated_at')
        read_only_fields = ('id', 'slug', 'created_at', 'updated_at')

    def get_created_by_email(self, obj):
        if obj.created_by and hasattr(obj.created_by, 'email'):
            return obj.created_by.email
        return None

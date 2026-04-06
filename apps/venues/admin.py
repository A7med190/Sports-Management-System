from django.contrib import admin
from .models import Venue, VenueImage


class VenueImageInline(admin.TabularInline):
    model = VenueImage
    extra = 1


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'country', 'capacity', 'is_active', 'created_at')
    list_filter = ('city', 'country', 'is_active')
    search_fields = ('name', 'address', 'city')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [VenueImageInline]


@admin.register(VenueImage)
class VenueImageAdmin(admin.ModelAdmin):
    list_display = ('venue', 'is_primary', 'created_at')

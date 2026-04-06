from django.contrib import admin
from .models import Event, EventImage, Category


class EventImageInline(admin.TabularInline):
    model = EventImage
    extra = 1


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('name', 'sport', 'venue', 'organizer', 'status', 'start_date', 'current_participants', 'max_participants')
    list_filter = ('status', 'sport', 'venue__city')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('status',)
    inlines = [EventImageInline]
    date_hierarchy = 'start_date'


@admin.register(EventImage)
class EventImageAdmin(admin.ModelAdmin):
    list_display = ('event', 'caption', 'created_at')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'sport', 'age_min', 'age_max', 'gender', 'is_active')
    list_filter = ('sport', 'gender', 'is_active')
    search_fields = ('name', 'description')

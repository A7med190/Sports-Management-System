from django.contrib import admin
from .models import Registration


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('id', 'event', 'user', 'team', 'status', 'payment_status', 'registered_at')
    list_filter = ('status', 'payment_status', 'event')
    search_fields = ('user__email', 'team__name', 'event__name')
    date_hierarchy = 'registered_at'
    actions = ['bulk_approve', 'bulk_reject']

    def bulk_approve(self, request, queryset):
        updated = queryset.filter(status='PENDING').update(status='APPROVED')
        self.message_user(request, f'{updated} registrations approved.')
    bulk_approve.short_description = 'Approve selected registrations'

    def bulk_reject(self, request, queryset):
        updated = queryset.filter(status='PENDING').update(status='REJECTED')
        self.message_user(request, f'{updated} registrations rejected.')
    bulk_reject.short_description = 'Reject selected registrations'

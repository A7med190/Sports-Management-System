from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'registration', 'amount', 'currency', 'method', 'status', 'created_at')
    list_filter = ('status', 'method', 'currency')
    search_fields = ('registration__user__email', 'transaction_id')
    date_hierarchy = 'created_at'
    actions = ['export_csv']

    def export_csv(self, request, queryset):
        import csv
        from django.http import HttpResponse
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="payments.csv"'
        writer = csv.writer(response)
        writer.writerow(['ID', 'Registration', 'Amount', 'Currency', 'Method', 'Status', 'Created'])
        for p in queryset:
            writer.writerow([p.id, p.registration, p.amount, p.currency, p.method, p.status, p.created_at])
        return response
    export_csv.short_description = 'Export selected payments as CSV'

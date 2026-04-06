from django.contrib import admin
from .models import Result, ResultDispute


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ('id', 'match', 'score_a', 'score_b', 'is_verified', 'created_at')
    list_filter = ('is_verified',)
    search_fields = ('match__event__name',)


@admin.register(ResultDispute)
class ResultDisputeAdmin(admin.ModelAdmin):
    list_display = ('id', 'result', 'user', 'status', 'created_at')
    list_filter = ('status',)

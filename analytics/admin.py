from django.contrib import admin
from analytics.models import AnalyticsSummary

@admin.register(AnalyticsSummary)
class AnalyticsSummaryAdmin(admin.ModelAdmin):
    list_display = ('user', 'quiz_attempt', 'created_at')
    search_fields = ('user__email',)
    readonly_fields = ('created_at',)

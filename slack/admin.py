from django.contrib import admin
from .models import SlackIntegration

@admin.register(SlackIntegration)
class SlackIntegrationAdmin(admin.ModelAdmin):
    list_display = ['user', 'workspace_name', 'workspace_id', 'created_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__username', 'workspace_name', 'workspace_id']
    readonly_fields = ['created_at', 'updated_at']

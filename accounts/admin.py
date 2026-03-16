from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.db.models import Exists, OuterRef

from .models import ZipelineApiKey, Integration
from google_ads.models import GoogleAdsProject
from google_analytics.models import GoogleAnalyticsProject
from google_search_console.models import GoogleSearchConsoleProject
from facebook_ads.models import FacebookAdsProject
from hubspot_crm.models import HubspotCrmProject
from linkedin_ads.models import LinkedinAdsProject
from slack.models import SlackIntegration


# --- Custom User Admin with integration status columns ---
admin.site.unregister(User)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = [
        'username', 'email', 'first_name', 'last_name', 'is_staff',
        'has_google_ads', 'has_google_analytics', 'has_google_search_console',
        'has_facebook_ads', 'has_hubspot_crm', 'has_linkedin_ads', 'has_slack',
    ]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.annotate(
            _has_google_ads=Exists(GoogleAdsProject.objects.filter(user=OuterRef('pk'))),
            _has_google_analytics=Exists(GoogleAnalyticsProject.objects.filter(user=OuterRef('pk'))),
            _has_google_search_console=Exists(GoogleSearchConsoleProject.objects.filter(user=OuterRef('pk'))),
            _has_facebook_ads=Exists(FacebookAdsProject.objects.filter(user=OuterRef('pk'))),
            _has_hubspot_crm=Exists(HubspotCrmProject.objects.filter(user=OuterRef('pk'))),
            _has_linkedin_ads=Exists(LinkedinAdsProject.objects.filter(user=OuterRef('pk'))),
            _has_slack=Exists(SlackIntegration.objects.filter(user=OuterRef('pk'))),
        )
        return qs

    @admin.display(boolean=True, description='Google Ads')
    def has_google_ads(self, obj):
        return obj._has_google_ads

    @admin.display(boolean=True, description='Google Analytics')
    def has_google_analytics(self, obj):
        return obj._has_google_analytics

    @admin.display(boolean=True, description='Search Console')
    def has_google_search_console(self, obj):
        return obj._has_google_search_console

    @admin.display(boolean=True, description='Facebook Ads')
    def has_facebook_ads(self, obj):
        return obj._has_facebook_ads

    @admin.display(boolean=True, description='HubSpot CRM')
    def has_hubspot_crm(self, obj):
        return obj._has_hubspot_crm

    @admin.display(boolean=True, description='LinkedIn Ads')
    def has_linkedin_ads(self, obj):
        return obj._has_linkedin_ads

    @admin.display(boolean=True, description='Slack')
    def has_slack(self, obj):
        return obj._has_slack

# Register your models here.
@admin.register(Integration)
class IntegrationAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'name', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'display_name']
    readonly_fields = ['created_at', 'updated_at']
    list_editable = ['is_active']


@admin.register(ZipelineApiKey)
class ZipelineApiKeyAdmin(admin.ModelAdmin):
    list_display = ['user', 'api_key', 'role', 'get_allowed_integrations_count', 'created_at']
    list_filter = ['role', 'created_at', 'allowed_integrations']
    search_fields = ['user__username', 'api_key', 'user__email']
    readonly_fields = ['api_key', 'created_at', 'updated_at']
    filter_horizontal = ['allowed_integrations']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'api_key', 'role')
        }),
        ('Integration Access', {
            'fields': ('allowed_integrations',),
            'description': 'Select which integrations this API key can access. Admin role has access to all integrations regardless of this selection.'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_allowed_integrations_count(self, obj):
        """Display count of allowed integrations"""
        count = obj.allowed_integrations.count()
        if obj.role == 'admin':
            return f"All ({count} selected)"
        return count
    get_allowed_integrations_count.short_description = 'Allowed Integrations'
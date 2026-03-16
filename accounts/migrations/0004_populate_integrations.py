# Generated manually - Data migration to populate Integration model

from django.db import migrations


def populate_integrations(apps, schema_editor):
    """Populate the Integration model with existing integrations"""
    Integration = apps.get_model('accounts', 'Integration')
    
    integrations = [
        {'name': 'google_ads', 'display_name': 'Google Ads'},
        {'name': 'google_analytics', 'display_name': 'Google Analytics'},
        {'name': 'google_search_console', 'display_name': 'Google Search Console'},
        {'name': 'facebook_ads', 'display_name': 'Facebook Ads'},
        {'name': 'linkedin_ads', 'display_name': 'LinkedIn Ads'},
        {'name': 'hubspot_crm', 'display_name': 'HubSpot CRM'},
        {'name': 'slack', 'display_name': 'Slack'},
        {'name': 'chat', 'display_name': 'Chat'},
    ]
    
    for integration_data in integrations:
        Integration.objects.get_or_create(
            name=integration_data['name'],
            defaults={'display_name': integration_data['display_name'], 'is_active': True}
        )


def reverse_populate_integrations(apps, schema_editor):
    """Reverse migration - remove all integrations"""
    Integration = apps.get_model('accounts', 'Integration')
    Integration.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0003_add_integration_and_permissions'),
    ]

    operations = [
        migrations.RunPython(populate_integrations, reverse_populate_integrations),
    ]


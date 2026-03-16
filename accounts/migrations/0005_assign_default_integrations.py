# Generated manually - Assign default integrations to existing API keys based on role

from django.db import migrations


def assign_default_integrations(apps, schema_editor):
    """
    Assign default integrations to existing API keys based on their role.
    - Basic role: google_ads, google_analytics, google_search_console, facebook_ads
    - Premium role: All integrations (handled automatically in has_integration_access)
    - Admin role: All integrations (handled automatically in has_integration_access)
    - Custom role: No defaults
    """
    ZipelineApiKey = apps.get_model('accounts', 'ZipelineApiKey')
    Integration = apps.get_model('accounts', 'Integration')
    
    # Default integrations for basic role
    basic_integrations = [
        'google_ads',
        'google_analytics',
        'google_search_console',
        'facebook_ads',
    ]
    
    # Get Integration objects for basic role
    basic_integration_objs = Integration.objects.filter(
        name__in=basic_integrations,
        is_active=True
    )
    
    # Assign default integrations to basic role API keys that have no integrations
    basic_keys = ZipelineApiKey.objects.filter(role='basic')
    for key in basic_keys:
        if not key.allowed_integrations.exists():
            key.allowed_integrations.set(basic_integration_objs)
            print(f"Assigned default integrations to basic API key: {key.api_key[:8]}...")
    
    # Premium and Admin roles don't need explicit assignments
    # They get all access automatically via has_integration_access method
    print(f"Processed {basic_keys.count()} basic API keys")
    print("Premium and Admin roles have automatic access to all integrations")


def reverse_assign_default_integrations(apps, schema_editor):
    """Reverse migration - remove default integrations (optional)"""
    # This is optional - you may want to keep the integrations
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0004_populate_integrations'),
    ]

    operations = [
        migrations.RunPython(assign_default_integrations, reverse_assign_default_integrations),
    ]


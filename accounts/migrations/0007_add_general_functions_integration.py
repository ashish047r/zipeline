# Generated manually - Data migration to add general_functions integration

from django.db import migrations


def add_general_functions_integration(apps, schema_editor):
    """Add the general_functions integration to the Integration table"""
    Integration = apps.get_model('accounts', 'Integration')
    Integration.objects.get_or_create(
        name='general_functions',
        defaults={'display_name': 'General Functions', 'is_active': True}
    )


def reverse_general_functions_integration(apps, schema_editor):
    """Remove the general_functions integration"""
    Integration = apps.get_model('accounts', 'Integration')
    Integration.objects.filter(name='general_functions').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0006_merge_20260125_1449'),
    ]

    operations = [
        migrations.RunPython(
            add_general_functions_integration,
            reverse_general_functions_integration,
        ),
    ]

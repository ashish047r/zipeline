# Generated manually for role-based API key permissions

from django.db import migrations, models
import django.db.models.deletion
from django.utils import timezone


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_alter_zipelineapikey_api_key'),
    ]

    operations = [
        migrations.CreateModel(
            name='Integration',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(help_text="Unique identifier for the integration (e.g., 'google_ads')", max_length=50, unique=True)),
                ('display_name', models.CharField(help_text="Human-readable name (e.g., 'Google Ads')", max_length=100)),
                ('is_active', models.BooleanField(default=True, help_text='Whether this integration is currently available')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'ordering': ['display_name'],
            },
        ),
        migrations.AddField(
            model_name='zipelineapikey',
            name='role',
            field=models.CharField(choices=[('admin', 'Admin'), ('premium', 'Premium'), ('basic', 'Basic'), ('custom', 'Custom')], default='basic', help_text='Role type for this API key', max_length=20),
        ),
        migrations.AddField(
            model_name='zipelineapikey',
            name='created_at',
            field=models.DateTimeField(default=timezone.now),
        ),
        migrations.AddField(
            model_name='zipelineapikey',
            name='updated_at',
            field=models.DateTimeField(default=timezone.now),
        ),
        migrations.AddField(
            model_name='zipelineapikey',
            name='allowed_integrations',
            field=models.ManyToManyField(blank=True, help_text='Integrations this API key can access. Leave empty for role-based access.', to='accounts.integration'),
        ),
    ]


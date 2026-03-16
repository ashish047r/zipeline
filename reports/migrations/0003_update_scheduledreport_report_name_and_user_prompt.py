from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reports', '0002_alter_scheduledreport_day'),
    ]

    operations = [
        migrations.AlterField(
            model_name='scheduledreport',
            name='report_name',
            field=models.CharField(max_length=100),
        ),
        migrations.AddField(
            model_name='scheduledreport',
            name='user_prompt',
            field=models.TextField(
                blank=True,
                null=True,
                help_text='Optional extra instructions appended to the default prompt',
            ),
        ),
    ]


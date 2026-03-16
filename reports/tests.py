from django.test import TestCase
from django.contrib.auth.models import User

from .models import ScheduledReport
from .serializers import ScheduledReportSerializer


class ScheduledReportModelSerializerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password")

    def test_custom_report_name_and_user_prompt_persisted(self):
        """ScheduledReport should allow arbitrary report_name and store user_prompt."""
        payload = {
            "report_name": "My Custom Google Audit",
            "report_type": "daily",
            "day": ["Monday"],
            "time_hour": 9,
            "time_minute": 30,
            "time_period": "AM",
            "delivery_method": "email",
            "recipients": "test@example.com",
            "subject": "Custom Subject",
            "message": "Intro message",
            "user_prompt": "Focus on campaigns with CPA above target.",
            "is_active": True,
        }

        serializer = ScheduledReportSerializer(data=payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        report = serializer.save(user=self.user)

        self.assertEqual(report.report_name, payload["report_name"])
        self.assertEqual(report.user_prompt, payload["user_prompt"])

    def test_report_name_display_mirrors_report_name(self):
        """report_name_display in the serializer should mirror report_name."""
        report = ScheduledReport.objects.create(
            user=self.user,
            report_name="Friendly Name",
            report_type="daily",
            day=None,
            time_hour=10,
            time_minute=0,
            time_period="AM",
            delivery_method="email",
            recipients="test@example.com",
            subject="Subject",
            message="Msg",
            is_active=True,
        )

        data = ScheduledReportSerializer(report).data
        self.assertEqual(data["report_name"], "Friendly Name")
        self.assertEqual(data["report_name_display"], "Friendly Name")

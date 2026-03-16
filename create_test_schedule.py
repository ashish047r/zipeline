"""
Script to create a scheduled report for testing or production use.

Usage:
    python create_test_schedule.py

You can modify the variables below to customize the scheduled report.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'zipeline_mcp.settings')
django.setup()

from django.contrib.auth.models import User
from reports.models import ScheduledReport

# ===== CONFIGURATION - Modify these values =====
USERNAME = 'kushagra@growthspree.in'  # Change to your username
REPORT_NAME = 'google_ads_account_audit'  # 'google_ads_account_audit' or 'facebook_ads_account_audit'
REPORT_TYPE = 'daily'  # 'daily', 'weekly', or 'monthly'
DAY = None  # For weekly: 'monday', 'tuesday', etc. (None for daily/monthly)

# Time in IST (Indian Standard Time)
# For 4:25 PM IST, use: hour=4, minute=25, period='PM'
TIME_HOUR = 4
TIME_MINUTE = 25
TIME_PERIOD = 'PM'  # 'AM' or 'PM'

# Delivery method
DELIVERY_METHOD = 'email'  # 'email' or 'slack'
RECIPIENTS = 'kushagra@growthspree.in'  # Comma-separated emails (for email delivery)
SUBJECT = 'Daily Google Ads Account Audit Report'  # Email subject
CHANNEL = None  # Slack channel name (for Slack delivery)

MESSAGE = 'Please find the daily Google Ads audit report attached.'
IS_ACTIVE = True
# ===== END CONFIGURATION =====

def create_scheduled_report():
    """Create a scheduled report with the configured settings."""
    try:
        # Get user
        user = User.objects.get(username=USERNAME)
        print(f"Found user: {user.username}")
        
        # Validate delivery method requirements
        if DELIVERY_METHOD == 'email' and not RECIPIENTS:
            raise ValueError("Recipients are required for email delivery")
        if DELIVERY_METHOD == 'slack' and not CHANNEL:
            raise ValueError("Channel is required for Slack delivery")
        if REPORT_TYPE == 'weekly' and not DAY:
            raise ValueError("Day is required for weekly reports")
        
        # Create scheduled report
        report = ScheduledReport.objects.create(
            user=user,
            report_name=REPORT_NAME,
            report_type=REPORT_TYPE,
            day=DAY,
            time_hour=TIME_HOUR,
            time_minute=TIME_MINUTE,
            time_period=TIME_PERIOD,
            delivery_method=DELIVERY_METHOD,
            recipients=RECIPIENTS,
            subject=SUBJECT,
            channel=CHANNEL,
            message=MESSAGE,
            is_active=IS_ACTIVE
        )
        
        print("\n" + "="*60)
        print("Scheduled report created successfully!")
        print("="*60)
        print(f"Report ID: {report.id}")
        print(f"User: {user.username}")
        print(f"Report: {report.get_report_name_display()}")
        print(f"Type: {report.get_report_type_display()}")
        if REPORT_TYPE == 'weekly':
            print(f"Day: {report.get_day_display()}")
        print(f"Time: {report.time_hour:02d}:{report.time_minute:02d} {report.time_period} IST")
        
        print(f"Delivery: {report.get_delivery_method_display()}")
        if DELIVERY_METHOD == 'email':
            print(f"Recipients: {report.recipients}")
        else:
            print(f"Channel: {report.channel}")
        print(f"Active: {report.is_active}")
        print("="*60)
        print("\nNote: The scheduler will automatically pick this up when Django starts.")
        print("      Or restart Django to schedule it immediately.\n")
        
        return report
        
    except User.DoesNotExist:
        print(f"Error: User '{USERNAME}' not found!")
        print("Available users:")
        for u in User.objects.all():
            print(f"  - {u.username}")
        return None
    except Exception as e:
        print(f"Error creating scheduled report: {str(e)}")
        return None


if __name__ == '__main__':
    create_scheduled_report()


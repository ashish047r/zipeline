"""
Check the latest scheduled report and execution logs
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'zipeline_mcp.settings')
django.setup()

from reports.models import ScheduledReport, ReportExecutionLog

# Get the latest scheduled report
report = ScheduledReport.objects.last()

if report:
    print("="*70)
    print("LATEST SCHEDULED REPORT")
    print("="*70)
    print(f"Report ID: {report.id}")
    print(f"User: {report.user.username}")
    print(f"Report Name: {report.get_report_name_display()}")
    print(f"Type: {report.get_report_type_display()}")
    if report.day:
        print(f"Day: {report.get_day_display()}")
    print(f"Time: {report.time_hour:02d}:{report.time_minute:02d} {report.time_period} IST")
    hour_24, minute_24 = report.get_time_24h()
    print(f"24-hour format: {hour_24:02d}:{minute_24:02d} IST")
    print(f"Delivery Method: {report.get_delivery_method_display()}")
    if report.delivery_method == 'email':
        print(f"Recipients: {report.recipients}")
    else:
        print(f"Channel: {report.channel}")
    print(f"Active: {report.is_active}")
    print(f"Created: {report.created_at}")
    print("="*70)
    
    # Check execution logs
    logs = ReportExecutionLog.objects.filter(scheduled_report=report).order_by('-executed_at')[:5]
    print(f"\nEXECUTION LOGS (Last 5 executions):")
    print("="*70)
    if logs:
        for log in logs:
            print(f"Status: {log.status.upper()}")
            print(f"Executed At: {log.executed_at}")
            if log.execution_time_seconds:
                print(f"Execution Time: {log.execution_time_seconds:.2f} seconds")
            if log.error_message:
                print(f"Error: {log.error_message}")
            print("-"*70)
    else:
        print("No execution logs yet. Report has not been executed.")
    print("="*70)
else:
    print("No scheduled reports found.")


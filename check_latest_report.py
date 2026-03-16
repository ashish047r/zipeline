"""
Check the latest scheduled report (ID 5) details
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'zipeline_mcp.settings')
django.setup()

from reports.models import ScheduledReport, ReportExecutionLog

# Get report ID 5 (the latest one we created)
report = ScheduledReport.objects.get(id=5)

print("="*70)
print("LATEST SCHEDULED REPORT (ID: 5)")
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
logs = ReportExecutionLog.objects.filter(scheduled_report=report).order_by('-executed_at')[:10]
print(f"\nEXECUTION LOGS (Last 10 executions):")
print("="*70)
if logs:
    for i, log in enumerate(logs, 1):
        print(f"\nExecution #{i}:")
        print(f"  Status: {log.status.upper()}")
        print(f"  Executed At: {log.executed_at}")
        if log.execution_time_seconds:
            print(f"  Execution Time: {log.execution_time_seconds:.2f} seconds")
        if log.error_message:
            print(f"  Error: {log.error_message[:200]}...")  # Truncate long errors
        print("-"*70)
else:
    print("No execution logs yet. Report has not been executed.")
    print("The report will run at the scheduled time.")
print("="*70)

print("\n" + "="*70)
print("WHERE TO VIEW RESULTS:")
print("="*70)
print("1. API Endpoint (JWT Authentication required):")
print("   GET /api/reports/5/logs/")
print("   Returns JSON with execution logs")
print("\n2. Django Admin Panel:")
print("   http://localhost:8000/admin/reports/reportexecutionlog/")
print("   Filter by 'Scheduled Report' to see logs for this report")
print("\n3. API Endpoint - Report Details:")
print("   GET /api/reports/5/")
print("   Returns full report details including schedule info")
print("\n4. Email/Slack:")
print(f"   Results will be sent to: {report.recipients if report.delivery_method == 'email' else report.channel}")
print("="*70)


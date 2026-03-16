from django.contrib import admin
from .models import ScheduledReport, ReportExecutionLog
from .scheduler import schedule_report_job
import logging

logger = logging.getLogger(__name__)


@admin.register(ScheduledReport)
class ScheduledReportAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'report_name', 'report_type', 'delivery_method', 'is_active', 'created_at']
    list_filter = ['report_type', 'delivery_method', 'is_active', 'created_at']
    search_fields = ['user__username', 'report_name']
    readonly_fields = ['created_at', 'updated_at']
    
    def save_model(self, request, obj, form, change):
        """Override save to schedule the job when report is saved via admin"""
        super().save_model(request, obj, form, change)
        # Schedule the job after saving
        try:
            schedule_report_job(obj)
            logger.info(f"Report {obj.id} scheduled via admin panel")
        except Exception as e:
            logger.error(f"Error scheduling report {obj.id} via admin: {str(e)}")


@admin.register(ReportExecutionLog)
class ReportExecutionLogAdmin(admin.ModelAdmin):
    list_display = ['id', 'scheduled_report', 'executed_at', 'status', 'execution_time_seconds']
    list_filter = ['status', 'executed_at']
    readonly_fields = ['executed_at']
    search_fields = ['scheduled_report__report_name']

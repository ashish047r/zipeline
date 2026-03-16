from django.db import models
from django.contrib.auth.models import User
import json


class ScheduledReport(models.Model):
    REPORT_TYPE_CHOICES = [
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
    ]
    
    DELIVERY_METHOD_CHOICES = [
        ('email', 'Email'),
        ('slack', 'Slack'),
    ]
    
    DAY_CHOICES = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scheduled_reports')
    report_name = models.CharField(max_length=100)
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES)
    
    # Day selection - stored as JSON list
    # Daily: ["Monday", "Tuesday", ...] (multiple days, default all)
    # Weekly: ["Monday"] (single day)
    # Monthly: ["28"] (single date, day of month)
    day = models.TextField(null=True, blank=True, help_text="JSON array of days or dates")
    
    # Time fields
    time_hour = models.IntegerField(default=0)  # 0-23
    time_minute = models.IntegerField(default=0)  # 0-59
    time_period = models.CharField(max_length=2, choices=[('AM', 'AM'), ('PM', 'PM')], default='AM')
    
    # Delivery method
    delivery_method = models.CharField(max_length=20, choices=DELIVERY_METHOD_CHOICES)
    
    # Email fields
    recipients = models.TextField(blank=True, null=True, help_text="Comma-separated email addresses")
    subject = models.CharField(max_length=255, blank=True, null=True)
    
    # Slack fields
    channel = models.CharField(max_length=255, blank=True, null=True)
    
    # Message for both email and Slack
    message = models.TextField(blank=True, null=True)

    # Optional user-specific prompt to customize the audit generation
    user_prompt = models.TextField(blank=True, null=True, help_text="Optional extra instructions appended to the default prompt")
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.report_name} - {self.get_report_type_display()} - {self.user.username}"
    
    def get_time_24h(self):
        """Convert 12-hour format to 24-hour format"""
        hour = self.time_hour
        if self.time_period == 'PM' and hour != 12:
            hour += 12
        elif self.time_period == 'AM' and hour == 12:
            hour = 0
        return hour, self.time_minute
    
    def get_recipients_list(self):
        """Get recipients as a list"""
        if self.recipients:
            return [email.strip() for email in self.recipients.split(',') if email.strip()]
        return []
    
    def get_day_list(self):
        """Get day field as a list"""
        if not self.day:
            # Default: all days for daily, empty for others
            if self.report_type == 'daily':
                return [day[1] for day in self.DAY_CHOICES]  # Return display names
            return []
        
        try:
            return json.loads(self.day)
        except (json.JSONDecodeError, TypeError):
            # Fallback for old format (single day string)
            if self.day:
                return [self.day]
            return []
    
    def set_day_list(self, day_list):
        """Set day field from a list"""
        if day_list:
            self.day = json.dumps(day_list)
        else:
            self.day = None


class ReportExecutionLog(models.Model):
    """Track execution history of scheduled reports"""
    scheduled_report = models.ForeignKey(ScheduledReport, on_delete=models.CASCADE, related_name='execution_logs')
    executed_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=[
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('running', 'Running'),
    ])
    error_message = models.TextField(blank=True, null=True)
    execution_time_seconds = models.FloatField(null=True, blank=True)
    
    class Meta:
        ordering = ['-executed_at']
    
    def __str__(self):
        return f"{self.scheduled_report} - {self.status} - {self.executed_at}"

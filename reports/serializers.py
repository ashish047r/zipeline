from rest_framework import serializers
from .models import ScheduledReport, ReportExecutionLog


class ScheduledReportSerializer(serializers.ModelSerializer):
    # Keep a display field for backward compatibility; it now mirrors the raw report_name
    report_name_display = serializers.CharField(source='report_name', read_only=True)
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    delivery_method_display = serializers.CharField(source='get_delivery_method_display', read_only=True)
    day = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_null=True,
        write_only=False  # Allow both read and write
    )
    # Explicitly define time fields to accept input (IntegerField)
    time_hour = serializers.IntegerField(required=False, allow_null=False)
    time_minute = serializers.IntegerField(required=False, allow_null=False)
    # Formatting to 2-digit strings happens in to_representation()
    
    class Meta:
        model = ScheduledReport
        fields = [
            'id', 'user', 'report_name', 'report_name_display',
            'report_type', 'report_type_display',
            'day',
            'time_hour', 'time_minute', 'time_period',
            'delivery_method', 'delivery_method_display',
            'recipients', 'subject', 'channel', 'message', 'user_prompt',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']
    
    def to_representation(self, instance):
        """Override to return day as list and time as 2-digit in response"""
        data = super().to_representation(instance)
        # Convert day from JSON string to list for response
        data['day'] = instance.get_day_list()
        # Convert time to 2-digit format
        data['time_hour'] = f"{instance.time_hour:02d}"
        data['time_minute'] = f"{instance.time_minute:02d}"
        return data
    
    def validate(self, data):
        """Validate that required fields are present based on delivery method and report type"""
        delivery_method = data.get('delivery_method')
        report_type = data.get('report_type')
        day = data.get('day')
        
        if delivery_method == 'email':
            if not data.get('recipients'):
                raise serializers.ValidationError({"recipients": "Recipients are required for email delivery"})
            if not data.get('subject'):
                raise serializers.ValidationError({"subject": "Subject is required for email delivery"})
        
        if delivery_method == 'slack':
            if not data.get('channel'):
                raise serializers.ValidationError({"channel": "Channel is required for Slack delivery"})
        
        # Validate day based on report type
        if report_type == 'daily':
            # Daily: day should be a list, default to all days if not provided
            if day is None:
                # Set default to all days
                data['day'] = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            elif not isinstance(day, list) or len(day) == 0:
                raise serializers.ValidationError({"day": "Day must be a list of days for daily reports"})
        elif report_type == 'weekly':
            # Weekly: day should be a list with exactly one day
            if not day or not isinstance(day, list) or len(day) != 1:
                raise serializers.ValidationError({"day": "Day must be a list with exactly one day for weekly reports"})
        elif report_type == 'monthly':
            # Monthly: day should be a list with exactly one date (1-31)
            if not day or not isinstance(day, list) or len(day) != 1:
                raise serializers.ValidationError({"day": "Day must be a list with exactly one date (1-31) for monthly reports"})
            try:
                date_num = int(day[0])
                if date_num < 1 or date_num > 31:
                    raise serializers.ValidationError({"day": "Date must be between 1 and 31 for monthly reports"})
            except (ValueError, TypeError):
                raise serializers.ValidationError({"day": "Date must be a valid number (1-31) for monthly reports"})
        
        return data
    
    def create(self, validated_data):
        """Create report and handle day field"""
        day = validated_data.pop('day', None)
        # Log validated_data to debug
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Creating report with validated_data: {validated_data}")
        report = ScheduledReport(**validated_data)
        if day:
            report.set_day_list(day)
        report.save()
        logger.info(f"Report created with time_hour={report.time_hour}, time_minute={report.time_minute}")
        return report
    
    def update(self, instance, validated_data):
        """Update report and handle day field"""
        day = validated_data.pop('day', None)
        # Log validated_data to debug
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Updating report with validated_data: {validated_data}")
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if day is not None:
            instance.set_day_list(day)
        instance.save()
        logger.info(f"Report updated with time_hour={instance.time_hour}, time_minute={instance.time_minute}")
        return instance


class ReportExecutionLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportExecutionLog
        fields = ['id', 'scheduled_report', 'executed_at', 'status', 'error_message', 'execution_time_seconds']
        read_only_fields = ['executed_at']


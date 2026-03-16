from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.shortcuts import get_object_or_404
from django.core.mail import send_mail
from django.conf import settings
import logging

from .models import ScheduledReport, ReportExecutionLog
from .serializers import ScheduledReportSerializer, ReportExecutionLogSerializer
from .tasks import send_test_email, send_test_slack_message
from .scheduler import schedule_report_job

logger = logging.getLogger(__name__)


class ScheduledReportListCreateView(APIView):
    """List all scheduled reports and create new ones"""
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    
    def get(self, request):
        """Get all scheduled reports for the authenticated user"""
        reports = ScheduledReport.objects.filter(user=request.user)
        serializer = ScheduledReportSerializer(reports, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def post(self, request):
        """Create a new scheduled report"""
        serializer = ScheduledReportSerializer(data=request.data)
        if serializer.is_valid():
            report = serializer.save(user=request.user)
            # Schedule the job
            try:
                schedule_report_job(report)
            except Exception as e:
                logger.error(f"Error scheduling report job: {str(e)}")
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ScheduledReportDetailView(APIView):
    """Retrieve, update, or delete a scheduled report"""
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    
    def get(self, request, pk):
        """Get a specific scheduled report"""
        report = get_object_or_404(ScheduledReport, pk=pk, user=request.user)
        serializer = ScheduledReportSerializer(report)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def put(self, request, pk):
        """Update a scheduled report"""
        report = get_object_or_404(ScheduledReport, pk=pk, user=request.user)
        serializer = ScheduledReportSerializer(report, data=request.data, partial=True)
        if serializer.is_valid():
            report = serializer.save()
            # Reschedule the job
            try:
                schedule_report_job(report)
            except Exception as e:
                logger.error(f"Error rescheduling report job: {str(e)}")
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, pk):
        """Delete a scheduled report"""
        report = get_object_or_404(ScheduledReport, pk=pk, user=request.user)
        # Remove the scheduled job
        try:
            from .scheduler import get_scheduler
            sched = get_scheduler()
            job_id = f"report_{report.id}"
            if sched.running:
                try:
                    sched.remove_job(job_id)
                except:
                    pass
        except Exception as e:
            logger.error(f"Error removing scheduled job: {str(e)}")
        report.delete()
        return Response({"message": "Report deleted successfully"}, status=status.HTTP_200_OK)


class SendTestEmailView(APIView):
    """Send a test email to the user"""
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    
    def post(self, request, pk):
        """Send test email for a scheduled report"""
        report = get_object_or_404(ScheduledReport, pk=pk, user=request.user)
        
        if report.delivery_method != 'email':
            return Response(
                {"error": "This report is not configured for email delivery"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate user has email
        if not request.user.email:
            return Response(
                {"error": "User email not found. Please add an email to your account."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            logger.info(f"Test email request for report {pk} by user {request.user.username} to {request.user.email}")
            send_test_email(report, request.user.email)
            return Response(
                {
                    "message": "Test email sent successfully",
                    "recipient": request.user.email,
                    "note": "Please check your inbox and spam folder. If you don't see it, check server logs for details."
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error sending test email: {error_msg}", exc_info=True)
            return Response(
                {
                    "error": f"Failed to send test email: {error_msg}",
                    "recipient": request.user.email,
                    "debug_info": "Check server logs for detailed error information"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SendTestSlackMessageView(APIView):
    """Send a test Slack message"""
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    
    def post(self, request, pk):
        """Send test Slack message for a scheduled report"""
        report = get_object_or_404(ScheduledReport, pk=pk, user=request.user)
        
        if report.delivery_method != 'slack':
            return Response(
                {"error": "This report is not configured for Slack delivery"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if user has Slack integration
        from slack.models import SlackIntegration
        try:
            SlackIntegration.objects.get(user=request.user)
        except SlackIntegration.DoesNotExist:
            return Response(
                {"error": "Slack integration not found. Please connect your Slack account first."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            send_test_slack_message(report, report.channel)
            return Response(
                {"message": "Test message will be sent to your channel in 2-5 mins"},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            logger.error(f"Error sending test Slack message: {str(e)}")
            return Response(
                {"error": f"Failed to send test message: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReportExecutionLogView(APIView):
    """Get execution logs for a scheduled report"""
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]
    
    def get(self, request, pk):
        """Get execution logs for a specific report"""
        report = get_object_or_404(ScheduledReport, pk=pk, user=request.user)
        logs = ReportExecutionLog.objects.filter(scheduled_report=report)[:50]  # Last 50 executions
        serializer = ReportExecutionLogSerializer(logs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

"""
Scheduler service to run scheduled reports using APScheduler
"""
import logging
import atexit
from datetime import datetime
from calendar import monthrange
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from django.conf import settings
import pytz

from .models import ScheduledReport
from .tasks import execute_scheduled_report

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = None


def get_scheduler():
    """Get or create the scheduler instance"""
    global scheduler
    if scheduler is None:
        # Use Django's timezone setting for the scheduler
        timezone_str = settings.TIME_ZONE
        tz = pytz.timezone(timezone_str)
        scheduler = BackgroundScheduler(
            timezone=tz,
            # Configure job defaults for better reliability
            job_defaults={
                'coalesce': True,  # Combine multiple missed executions into one
                'max_instances': 3,  # Allow up to 3 concurrent instances
                'misfire_grace_time': 300  # 5 minutes grace time for missed jobs
            }
        )
        # Register shutdown handler
        atexit.register(lambda: scheduler.shutdown() if scheduler and scheduler.running else None)
    return scheduler


def schedule_report_job(report):
    """
    Schedule a job for a specific report
    """
    sched = get_scheduler()
    job_id = f"report_{report.id}"
    
    # Remove existing job if it exists
    try:
        sched.remove_job(job_id)
    except:
        pass
    
    if not report.is_active:
        return
    
    # Ensure scheduler is running
    if not sched.running:
        sched.start()
    
    # Get time in 24-hour format
    hour, minute = report.get_time_24h()
    
    # Get day list from report
    day_list = report.get_day_list()
    
    # Schedule based on report type
    if report.report_type == 'daily':
        # Daily: schedule for multiple days
        if not day_list:
            # Default to all days if not specified
            day_list = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        
        # Map day names to cron day numbers (0=Monday, 6=Sunday)
        day_map = {
            'Monday': 0,
            'Tuesday': 1,
            'Wednesday': 2,
            'Thursday': 3,
            'Friday': 4,
            'Saturday': 5,
            'Sunday': 6,
        }
        
        # Convert day names to cron day numbers
        day_numbers = [day_map.get(day, 0) for day in day_list if day in day_map]
        
        if day_numbers:
            # Schedule for multiple days
            trigger = CronTrigger(day_of_week=','.join(map(str, day_numbers)), hour=hour, minute=minute)
        else:
            logger.error(f"Invalid day list for daily report: {day_list}")
            return
            
    elif report.report_type == 'weekly':
        # Weekly: single day
        if not day_list or len(day_list) != 1:
            logger.error(f"Weekly report must have exactly one day, got: {day_list}")
            return
        
        # Map day names to cron day numbers (0=Monday, 6=Sunday)
        day_map = {
            'Monday': 0,
            'Tuesday': 1,
            'Wednesday': 2,
            'Thursday': 3,
            'Friday': 4,
            'Saturday': 5,
            'Sunday': 6,
        }
        
        day_name = day_list[0]
        day_of_week = day_map.get(day_name)
        
        if day_of_week is None:
            logger.error(f"Invalid day for weekly report: {day_name}")
            return
        
        trigger = CronTrigger(day_of_week=day_of_week, hour=hour, minute=minute)
        
    elif report.report_type == 'monthly':
        # Monthly: single date with last day snap feature
        if not day_list or len(day_list) != 1:
            logger.error(f"Monthly report must have exactly one date, got: {day_list}")
            return
        
        try:
            target_date = int(day_list[0])
            if target_date < 1 or target_date > 31:
                logger.error(f"Invalid date for monthly report: {target_date}")
                return
        except (ValueError, TypeError):
            logger.error(f"Invalid date format for monthly report: {day_list[0]}")
            return
        
        # For monthly reports, handle last day snap feature
        # If target_date is 31, 30, or 29, we need to handle months with fewer days
        # Schedule for the last few days (28-31) so the job can check if it's the right day
        if target_date > 28:
            # Schedule for days 28-31, and execute_scheduled_report will check if today matches target or is last day
            trigger = CronTrigger(day="28,29,30,31", hour=hour, minute=minute)
            logger.info(f"Monthly report scheduled for day {target_date}. Will run on last day of month if target date doesn't exist.")
        else:
            trigger = CronTrigger(day=target_date, hour=hour, minute=minute)
    else:
        logger.error(f"Unknown report type: {report.report_type}")
        return
    
    # Calculate next run time for logging
    timezone_str = settings.TIME_ZONE
    tz = pytz.timezone(timezone_str)
    now = datetime.now(tz)
    next_run = trigger.get_next_fire_time(None, now)
    
    sched.add_job(
        execute_scheduled_report,
        trigger=trigger,
        id=job_id,
        args=[report.id],
        replace_existing=True,
        misfire_grace_time=300,  # 5 minutes grace time for this specific job
        coalesce=True,  # Combine missed executions
        max_instances=3,  # Allow concurrent instances
    )
    
    if next_run:
        logger.info(f"Scheduled job for report {report.id}: {report.report_type} at {hour:02d}:{minute:02d} IST")
        logger.info(f"  Next run time: {next_run.strftime('%Y-%m-%d %H:%M:%S %Z')}")
        time_until_run = (next_run - now).total_seconds()
        if time_until_run < 3600:  # Less than 1 hour
            logger.info(f"  Will run in {int(time_until_run/60)} minutes")
    else:
        logger.warning(f"Could not determine next run time for report {report.id}")


def schedule_all_reports():
    """
    Schedule all active reports
    """
    reports = ScheduledReport.objects.filter(is_active=True)
    for report in reports:
        schedule_report_job(report)
    logger.info(f"Scheduled {reports.count()} active reports")


def start_scheduler():
    """
    Start the scheduler and schedule all existing reports
    """
    import json
    import time
    # #region agent log
    try:
        with open(r'c:\Kushagra\zipeline_mcp_platform\.cursor\debug.log', 'a', encoding='utf-8') as f:
            f.write(json.dumps({
                'id': f'log_{int(time.time())}_start_sched_entry',
                'timestamp': int(time.time() * 1000),
                'location': 'reports/scheduler.py:start_scheduler',
                'message': 'start_scheduler called',
                'data': {},
                'sessionId': 'debug-session',
                'runId': 'run1',
                'hypothesisId': 'B'
            }) + '\n')
    except: pass
    # #endregion
    sched = get_scheduler()
    # #region agent log
    try:
        with open(r'c:\Kushagra\zipeline_mcp_platform\.cursor\debug.log', 'a', encoding='utf-8') as f:
            f.write(json.dumps({
                'id': f'log_{int(time.time())}_sched_status',
                'timestamp': int(time.time() * 1000),
                'location': 'reports/scheduler.py:start_scheduler',
                'message': 'Scheduler status check',
                'data': {'running': sched.running, 'scheduler_exists': sched is not None},
                'sessionId': 'debug-session',
                'runId': 'run1',
                'hypothesisId': 'B'
            }) + '\n')
    except: pass
    # #endregion
    if sched.running:
        logger.warning("Scheduler is already running")
        # #region agent log
        try:
            with open(r'c:\Kushagra\zipeline_mcp_platform\.cursor\debug.log', 'a', encoding='utf-8') as f:
                f.write(json.dumps({
                    'id': f'log_{int(time.time())}_sched_already_running',
                    'timestamp': int(time.time() * 1000),
                    'location': 'reports/scheduler.py:start_scheduler',
                    'message': 'Scheduler already running, skipping start',
                    'data': {},
                    'sessionId': 'debug-session',
                    'runId': 'run1',
                    'hypothesisId': 'B'
                }) + '\n')
        except: pass
        # #endregion
        return
    
    sched.start()
    # #region agent log
    try:
        with open(r'c:\Kushagra\zipeline_mcp_platform\.cursor\debug.log', 'a', encoding='utf-8') as f:
            f.write(json.dumps({
                'id': f'log_{int(time.time())}_sched_started',
                'timestamp': int(time.time() * 1000),
                'location': 'reports/scheduler.py:start_scheduler',
                'message': 'Scheduler.start() called',
                'data': {'running_after_start': sched.running},
                'sessionId': 'debug-session',
                'runId': 'run1',
                'hypothesisId': 'B'
            }) + '\n')
    except: pass
    # #endregion
    schedule_all_reports()
    # #region agent log
    try:
        with open(r'c:\Kushagra\zipeline_mcp_platform\.cursor\debug.log', 'a', encoding='utf-8') as f:
            f.write(json.dumps({
                'id': f'log_{int(time.time())}_after_schedule_all',
                'timestamp': int(time.time() * 1000),
                'location': 'reports/scheduler.py:start_scheduler',
                'message': 'schedule_all_reports completed',
                'data': {'running': sched.running, 'job_count': len(sched.get_jobs())},
                'sessionId': 'debug-session',
                'runId': 'run1',
                'hypothesisId': 'B'
            }) + '\n')
    except: pass
    # #endregion
    logger.info("Scheduler started successfully")


def stop_scheduler():
    """
    Stop the scheduler
    """
    sched = get_scheduler()
    if sched.running:
        sched.shutdown()
        logger.info("Scheduler stopped")


# This will be called when Django starts
def initialize_scheduler():
    """
    Initialize scheduler when Django app is ready
    """
    try:
        start_scheduler()
    except Exception as e:
        logger.error(f"Error starting scheduler: {str(e)}")


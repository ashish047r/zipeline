from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)


class ReportsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'reports'
    
    def ready(self):
        """
        Initialize scheduler when app is ready.
        Only starts scheduler in development mode (Django runserver).
        In production with Gunicorn, scheduler should run as separate process.
        """
        import os
        
        # Check if we're running under Gunicorn
        # Gunicorn sets SERVER_SOFTWARE environment variable
        is_gunicorn = 'gunicorn' in os.environ.get('SERVER_SOFTWARE', '').lower()
        
        # Check if we're running the scheduler management command
        # When running 'python manage.py run_scheduler', we don't want to start scheduler here
        is_scheduler_command = 'run_scheduler' in os.sys.argv if hasattr(os, 'sys') else False
        
        # Check if we're in a migration or test
        is_migration = 'migrate' in os.sys.argv if hasattr(os, 'sys') else False
        is_test = 'test' in os.sys.argv if hasattr(os, 'sys') else False
        
        # Only start scheduler in development (Django runserver)
        # RUN_MAIN is set by Django's development server
        should_start_scheduler = (
            os.environ.get('RUN_MAIN') == 'true' and
            not is_gunicorn and
            not is_scheduler_command and
            not is_migration and
            not is_test
        )
        
        if should_start_scheduler:
            try:
                from .scheduler import initialize_scheduler
                logger.info("Starting scheduler in development mode...")
                initialize_scheduler()
            except Exception as e:
                logger.error(f"Error initializing scheduler: {str(e)}", exc_info=True)
        else:
            if is_gunicorn:
                logger.info("Running under Gunicorn - scheduler should run as separate process")
            elif is_scheduler_command:
                logger.info("Scheduler command detected - skipping auto-start")
            else:
                logger.debug("Skipping scheduler initialization (migration/test mode or not main process)")
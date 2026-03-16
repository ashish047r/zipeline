"""
Django management command to run APScheduler as a standalone process.

This command should be run as a separate systemd service in production.
Usage: python manage.py run_scheduler
"""

import signal
import sys
import logging
from django.core.management.base import BaseCommand
from reports.scheduler import start_scheduler, stop_scheduler, get_scheduler

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run APScheduler as a standalone process for scheduled reports'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.shutdown_requested = False

    def handle(self, *args, **options):
        """Main entry point for the command"""
        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        self.stdout.write(self.style.SUCCESS('Starting APScheduler...'))
        
        try:
            # Start the scheduler
            start_scheduler()
            
            sched = get_scheduler()
            if not sched.running:
                self.stdout.write(self.style.ERROR('Failed to start scheduler'))
                sys.exit(1)
            
            self.stdout.write(self.style.SUCCESS('APScheduler started successfully'))
            self.stdout.write(f'Active jobs: {len(sched.get_jobs())}')
            
            # Keep the process alive
            self.stdout.write('Scheduler is running. Press Ctrl+C to stop.')
            
            # Wait for shutdown signal
            while not self.shutdown_requested:
                try:
                    import time
                    time.sleep(1)
                except KeyboardInterrupt:
                    break
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error running scheduler: {str(e)}'))
            logger.exception('Error in run_scheduler command')
            sys.exit(1)
        finally:
            self._shutdown()

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        self.stdout.write(self.style.WARNING(f'\nReceived signal {signum}. Shutting down scheduler...'))
        self.shutdown_requested = True

    def _shutdown(self):
        """Gracefully shutdown the scheduler"""
        try:
            stop_scheduler()
            self.stdout.write(self.style.SUCCESS('Scheduler stopped successfully'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error stopping scheduler: {str(e)}'))
            logger.exception('Error stopping scheduler')

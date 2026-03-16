# Reports Scheduling System - Setup Guide

## Overview

I've successfully created a complete reports scheduling system for your Django project. Here's what has been implemented:

## What's Been Created

### 1. New Django App: `reports`
   - **Models**: `ScheduledReport` and `ReportExecutionLog`
   - **Views**: CRUD operations, test email/Slack functionality
   - **Scheduler**: Automatic execution of reports using APScheduler
   - **Tasks**: Functions to execute audits and send notifications

### 2. Files Created

```
reports/
├── __init__.py
├── admin.py          # Admin interface for reports
├── apps.py           # App config with scheduler initialization
├── models.py         # ScheduledReport and ReportExecutionLog models
├── serializers.py    # DRF serializers
├── views.py          # API views for CRUD operations
├── urls.py           # URL routing
├── tasks.py          # Audit functions and notification sending
├── scheduler.py      # APScheduler integration
└── README.md         # Detailed documentation
```

### 3. Updated Files
   - `zipeline_mcp/settings.py` - Added reports app
   - `zipeline_mcp/urls.py` - Added reports URLs
   - `requirements.txt` - Added APScheduler and slack-sdk

## Installation Steps

### 1. Install Dependencies

```bash
pip install APScheduler==3.10.4 slack-sdk==3.30.0
```

Or install all requirements:
```bash
pip install -r requirements.txt
```

### 2. Run Migrations

```bash
python manage.py makemigrations reports
python manage.py migrate
```

### 3. Configure Slack (Optional)

If you want to use Slack notifications, add to `zipeline_mcp/settings.py`:

```python
SLACK_BOT_TOKEN = 'xoxb-your-slack-bot-token-here'
```

**To get a Slack Bot Token:**
1. Go to https://api.slack.com/apps
2. Create a new app
3. Add `chat:write` scope in OAuth & Permissions
4. Install to workspace
5. Copy the Bot User OAuth Token

## API Endpoints

All endpoints require JWT authentication.

### List/Create Reports
- `GET /api/reports/` - List all reports
- `POST /api/reports/` - Create new report

### Manage Reports
- `GET /api/reports/<id>/` - Get report details
- `PUT /api/reports/<id>/` - Update report
- `DELETE /api/reports/<id>/` - Delete report

### Test Functions
- `POST /api/reports/<id>/send-test-email/` - Send test email
- `POST /api/reports/<id>/send-test-slack/` - Send test Slack message

### Logs
- `GET /api/reports/<id>/logs/` - Get execution logs

## Example API Requests

### Create Weekly Email Report

```bash
POST /api/reports/
Authorization: Bearer <your-jwt-token>
Content-Type: application/json

{
    "report_name": "google_ads_account_audit",
    "report_type": "weekly",
    "day": "monday",
    "time_hour": 9,
    "time_minute": 0,
    "time_period": "AM",
    "delivery_method": "email",
    "recipients": "user@example.com",
    "subject": "Weekly Google Ads Audit",
    "message": "Please find the weekly audit report."
}
```

### Create Daily Slack Report

```bash
POST /api/reports/
Authorization: Bearer <your-jwt-token>
Content-Type: application/json

{
    "report_name": "facebook_ads_account_audit",
    "report_type": "daily",
    "time_hour": 2,
    "time_minute": 30,
    "time_period": "PM",
    "delivery_method": "slack",
    "channel": "gs-tech",
    "message": "Daily Facebook Ads audit report"
}
```

## Implementing Your Audit Functions

The placeholder functions are in `reports/tasks.py`. Replace them with your actual implementations:

```python
def google_audit():
    """
    Your Google Ads Account Audit implementation
    Returns: string (formatted report content)
    """
    # TODO: Implement your actual audit logic
    # Example:
    # - Fetch Google Ads data
    # - Analyze account performance
    # - Generate report
    return "Your formatted report here"

def facebook_audit():
    """
    Your Facebook Ads Account Audit implementation
    Returns: string (formatted report content)
    """
    # TODO: Implement your actual audit logic
    return "Your formatted report here"
```

## How It Works

1. **Scheduling**: When a report is created/updated, it's automatically scheduled using APScheduler
2. **Execution**: At the scheduled time, the scheduler calls `execute_scheduled_report()`
3. **Audit**: The appropriate audit function (`google_audit()` or `facebook_audit()`) is executed
4. **Delivery**: The report is sent via Email or Slack based on configuration
5. **Logging**: Execution results are logged in `ReportExecutionLog`

## Scheduler Behavior

- The scheduler starts automatically when Django starts (via `reports/apps.py`)
- It loads all active reports and schedules them
- Reports are executed at the specified times
- The scheduler runs in the same process as Django

## Production Deployment (AWS EC2)

1. **Install dependencies** on your EC2 instance
2. **Run migrations**
3. **Set environment variables** (if needed):
   ```bash
   export SLACK_BOT_TOKEN='your-token'
   ```
4. **Start Django server**:
   ```bash
   gunicorn zipeline_mcp.wsgi:application --bind 0.0.0.0:8000
   ```
5. **Use a process manager** (systemd/supervisor) to keep it running

## Report Types

- **Daily**: Runs every day at specified time
- **Weekly**: Runs on specified day of week at specified time
- **Monthly**: Runs on the 1st of every month at specified time

## Delivery Methods

- **Email**: Requires `recipients` (comma-separated) and `subject`
- **Slack**: Requires `channel` name

## Notes

- All times are in UTC (configured in settings)
- The scheduler automatically handles timezone conversions
- Reports must be active (`is_active=True`) to be scheduled
- Execution logs track success/failure and execution time
- Test functions send to user's email or specified channel

## Troubleshooting

1. **Scheduler not starting**: Check Django logs for errors in `reports/apps.py`
2. **Reports not executing**: Verify report is active and scheduler is running
3. **Email not sending**: Check email configuration in settings.py
4. **Slack not working**: Verify SLACK_BOT_TOKEN is set and bot has permissions

## Next Steps

1. Install dependencies
2. Run migrations
3. Implement your actual `google_audit()` and `facebook_audit()` functions
4. Test the API endpoints
5. Configure Slack (if needed)
6. Deploy to production

For more details, see `reports/README.md`.


# Reports Scheduling System

This module provides functionality to schedule and execute reports (Google Ads Audit, Facebook Ads Audit, etc.) and deliver them via Email or Slack.

## Features

1. **Schedule Reports**: Create scheduled reports with:
   - Report type (Daily, Weekly, Monthly)
   - Time selection (12-hour format with AM/PM)
   - Day selection (for weekly reports)
   - Delivery method (Email or Slack)
   - Custom messages

2. **Manage Reports**: 
   - List all scheduled reports
   - Edit existing reports
   - Delete reports
   - View execution logs

3. **Test Functionality**:
   - Send test emails
   - Send test Slack messages

4. **Automatic Execution**: Reports are automatically executed at scheduled times using APScheduler

## API Endpoints

### List/Create Reports
- **GET** `/api/reports/` - List all scheduled reports for authenticated user
- **POST** `/api/reports/` - Create a new scheduled report

### Report Details
- **GET** `/api/reports/<id>/` - Get a specific report
- **PUT** `/api/reports/<id>/` - Update a report
- **DELETE** `/api/reports/<id>/` - Delete a report

### Test Functions
- **POST** `/api/reports/<id>/send-test-email/` - Send test email
- **POST** `/api/reports/<id>/send-test-slack/` - Send test Slack message

### Execution Logs
- **GET** `/api/reports/<id>/logs/` - Get execution logs for a report

## Request/Response Examples

### Create a Weekly Report (Email)

```json
POST /api/reports/
{
    "report_name": "google_ads_account_audit",
    "report_type": "weekly",
    "day": "monday",
    "time_hour": 9,
    "time_minute": 0,
    "time_period": "AM",
    "delivery_method": "email",
    "recipients": "user1@example.com, user2@example.com",
    "subject": "Weekly Google Ads Audit Report",
    "message": "Please find the weekly audit report attached."
}
```

### Create a Daily Report (Slack)

```json
POST /api/reports/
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

## Configuration

### Email Configuration
Email is already configured in `settings.py`. Make sure these settings are correct:
- `EMAIL_HOST`
- `EMAIL_PORT`
- `EMAIL_HOST_USER`
- `EMAIL_HOST_PASSWORD`
- `DEFAULT_FROM_EMAIL`

### Slack Configuration
To enable Slack notifications, add your Slack Bot Token to `settings.py`:

```python
SLACK_BOT_TOKEN = 'xoxb-your-slack-bot-token-here'
```

**How to get a Slack Bot Token:**
1. Go to https://api.slack.com/apps
2. Create a new app or select an existing one
3. Go to "OAuth & Permissions"
4. Add the `chat:write` scope
5. Install the app to your workspace
6. Copy the "Bot User OAuth Token" (starts with `xoxb-`)

## Audit Functions

The system includes placeholder functions for:
- `google_audit()` - Google Ads Account Audit
- `facebook_audit()` - Facebook Ads Account Audit

**To implement your actual audit functions:**

1. Edit `reports/tasks.py`
2. Replace the placeholder functions with your actual implementation
3. Make sure they return a string (the report content)

Example:
```python
def google_audit():
    # Your actual audit logic here
    # Fetch data, analyze, format report
    report_content = "Your formatted report here"
    return report_content
```

## Scheduler

The scheduler automatically starts when Django starts (via `reports/apps.py`). It:
- Loads all active scheduled reports
- Schedules them according to their configuration
- Executes reports at the specified times
- Logs execution results

## Database Migrations

After setting up, run migrations:

```bash
python manage.py makemigrations reports
python manage.py migrate
```

## Production Deployment (AWS EC2)

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run migrations:**
   ```bash
   python manage.py migrate
   ```

3. **Set environment variables** (if using environment variables for sensitive data):
   ```bash
   export SLACK_BOT_TOKEN='your-token-here'
   ```

4. **Start the Django server:**
   ```bash
   python manage.py runserver 0.0.0.0:8000
   # Or use gunicorn for production:
   gunicorn zipeline_mcp.wsgi:application --bind 0.0.0.0:8000
   ```

5. **Ensure scheduler runs**: The scheduler starts automatically when Django starts. Make sure your server process stays running (use systemd, supervisor, or similar).

## Notes

- The scheduler runs in the same process as Django
- For high-availability setups, consider using Celery instead of APScheduler
- Reports are executed synchronously - long-running audits may block the scheduler
- Execution logs are stored in the `ReportExecutionLog` model


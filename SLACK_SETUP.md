# Slack Integration Setup Guide

## Overview

The Slack integration has been successfully added to your Django project. Users can now connect their Slack workspace and use it for scheduled reports and notifications.

## What's Been Created

### 1. New Django App: `slack`
   - **Models**: `SlackIntegration` - stores user's Slack access tokens and workspace info
   - **Views**: OAuth flow, channel listing, test messaging
   - **URLs**: API endpoints for Slack operations
   - **Admin**: Admin interface for managing integrations

### 2. Files Created

```
slack/
├── __init__.py
├── admin.py          # Admin interface
├── apps.py           # App configuration
├── models.py         # SlackIntegration model
├── views.py          # API views for OAuth and operations
├── urls.py           # URL routing
└── migrations/       # Database migrations (to be created)
```

### 3. Updated Files
   - `zipeline_mcp/settings.py` - Added Slack app and credentials
   - `zipeline_mcp/urls.py` - Added Slack URLs
   - `accounts/integrations.py` - Added Slack status check
   - `reports/tasks.py` - Updated to use SlackIntegration model

## Configuration

### 1. Slack App Setup

1. Go to https://api.slack.com/apps
2. Click "Create New App" → "From scratch"
3. Enter app name (e.g., "Zipeline MCP")
4. Select your workspace
5. Go to "OAuth & Permissions" in the sidebar
6. Add the following Redirect URLs:
   - Development: `http://localhost:8000/integrations` (if testing locally)
   - Production: `https://mcp.zipeline.com/integrations`
7. Add the following Bot Token Scopes:
   - `chat:write` - Send messages
   - `channels:read` - View public channels
   - `groups:read` - View private channels
   - `users:read` - View users
   - `im:read` - View direct messages
   - `mpim:read` - View group direct messages
8. Go to "Install App to Workspace"
9. Copy the **Client ID** and **Client Secret**

### 2. Update Settings

The Slack credentials are already added to `settings.py`:

```python
SLACK_CLIENT_ID = '2172481492082.8748284645840'
SLACK_CLIENT_SECRET = '83d86f31989cd8dbc08f24902b0dcaf0'
SLACK_REDIRECT_URI = 'https://mcp.zipeline.com/integrations'
```

**For local development**, you may want to update `SLACK_REDIRECT_URI`:

```python
SLACK_REDIRECT_URI = 'http://localhost:8000/integrations'  # For local dev
```

## API Endpoints

All endpoints require JWT authentication (except `get-credentials` which uses API key).

### OAuth Flow

1. **Get Authorization URL**
   ```
   GET /api/slack/get-url/
   Authorization: Bearer <jwt-token>
   
   Response:
   {
     "authorization_url": "https://slack.com/oauth/v2/authorize?..."
   }
   ```

2. **Handle Callback / Get Token**
   ```
   POST /api/slack/get-token/
   Authorization: Bearer <jwt-token>
   Content-Type: application/json
   
   {
     "code": "oauth_code_from_slack"
   }
   
   Response:
   {
     "message": "Slack connection saved successfully",
     "workspace_name": "Your Workspace",
     "connected": true
   }
   ```

### Operations

3. **List Channels**
   ```
   GET /api/slack/list-channels/
   Authorization: Bearer <jwt-token>
   
   Response:
   {
     "channels": [
       {"id": "C123456", "name": "general"},
       {"id": "C789012", "name": "random"}
     ]
   }
   ```

4. **Send Test Message**
   ```
   POST /api/slack/send-test-message/
   Authorization: Bearer <jwt-token>
   Content-Type: application/json
   
   {
     "channel": "C123456",  # Channel ID or name
     "message": "Test message"
   }
   ```

5. **Detach Account**
   ```
   DELETE /api/slack/detach-account/
   Authorization: Bearer <jwt-token>
   ```

6. **Get Credentials (API Key Auth)**
   ```
   GET /api/slack/get-credentials/
   X-API-KEY: <api-key>
   
   Response:
   {
     "access_token": "xoxb-...",
     "workspace_id": "T123456",
     "workspace_name": "My Workspace",
     "team_id": "T123456",
     "bot_user_id": "U123456"
   }
   ```

## Integration with Reports

The Slack integration is automatically used by the reports system:

1. When creating a scheduled report with `delivery_method: "slack"`, the system will:
   - Use the user's connected Slack integration
   - Send reports to the specified channel
   - Handle channel joining automatically

2. Test messages can be sent via:
   - Reports API: `POST /api/reports/<id>/send-test-slack/`
   - Slack API: `POST /api/slack/send-test-message/`

## Database Migrations

Run migrations to create the SlackIntegration table:

```bash
python manage.py makemigrations slack
python manage.py migrate
```

## Integration Status

The Slack integration status is included in the integrations status endpoint:

```
GET /api/accounts/integrations-status/
Authorization: Bearer <jwt-token>

Response includes:
{
  ...
  "slack": {
    "status": "connected",
    "name": "My Workspace"
  }
  ...
}
```

## Usage Flow

1. **User connects Slack:**
   - Frontend calls `GET /api/slack/get-url/`
   - User is redirected to Slack OAuth
   - After authorization, Slack redirects to your callback URL with code
   - Frontend calls `POST /api/slack/get-token/` with the code
   - Integration is saved

2. **User creates scheduled report:**
   - User selects `delivery_method: "slack"`
   - User selects channel (can list channels via `GET /api/slack/list-channels/`)
   - Report is scheduled and will use the user's Slack integration

3. **Report execution:**
   - At scheduled time, system uses user's Slack integration
   - Sends report to specified channel
   - Logs execution results

## Troubleshooting

### "Slack integration not found"
- User needs to connect Slack account first via OAuth flow

### "Slack API error: channel_not_found"
- Channel ID might be incorrect
- Bot might not have access to private channels
- Try using channel name instead of ID

### "Slack API error: not_authed"
- Access token might be expired
- User needs to reconnect Slack account

### "Slack API error: missing_scope"
- Bot needs additional scopes
- Update scopes in Slack app settings and reinstall

## Security Notes

- Access tokens are stored in the database (encrypt if needed for production)
- Each user has their own Slack integration
- API key authentication is available for external access
- OAuth tokens should be refreshed if they expire (Slack tokens don't expire by default, but can be revoked)

## Production Deployment

1. Update `SLACK_REDIRECT_URI` in settings to production URL
2. Ensure Slack app redirect URLs include production domain
3. Run migrations on production database
4. Test OAuth flow end-to-end

## Next Steps

1. Run migrations
2. Test OAuth flow
3. Test channel listing
4. Test sending messages
5. Test with scheduled reports
6. Update frontend to integrate Slack connection UI


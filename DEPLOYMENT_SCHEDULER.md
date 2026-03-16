# APScheduler Deployment Guide for EC2

This guide explains how to deploy APScheduler as a separate systemd service on your EC2 instance.

## Problem Solved

When running Django with Gunicorn (multiple workers), each worker process tries to start its own scheduler instance, causing conflicts. This solution runs the scheduler as a separate, independent process.

## Changes Made

1. **Created Management Command**: `reports/management/commands/run_scheduler.py`
   - Standalone command to run the scheduler
   - Handles graceful shutdown on SIGTERM/SIGINT

2. **Updated `reports/apps.py`**:
   - Detects if running under Gunicorn
   - Skips scheduler initialization in Gunicorn workers
   - Only starts scheduler in development mode (Django runserver)

## Deployment Steps on EC2

### Step 1: Create Systemd Service File

Create the service file on your EC2 instance:

```bash
sudo nano /etc/systemd/system/apscheduler.service
```

Paste the following content:

```ini
[Unit]
Description=APScheduler daemon for zipeline_mcp_platform
After=network.target mysql.service
Requires=network.target

[Service]
Type=simple
User=ubuntu
Group=www-data
WorkingDirectory=/home/ubuntu/zipeline_mcp_platform
Environment="PATH=/home/ubuntu/zipeline_env/bin"
ExecStart=/home/ubuntu/zipeline_env/bin/python /home/ubuntu/zipeline_mcp_platform/manage.py run_scheduler
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Security settings
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

**Important**: Adjust paths if your setup differs:
- Virtual environment: `/home/ubuntu/zipeline_env/bin`
- Project directory: `/home/ubuntu/zipeline_mcp_platform`
- User: `ubuntu`
- Group: `www-data`

### Step 2: Reload Systemd and Enable Service

```bash
# Reload systemd to recognize the new service
sudo systemctl daemon-reload

# Enable the service to start on boot
sudo systemctl enable apscheduler.service

# Start the service
sudo systemctl start apscheduler.service
```

### Step 3: Verify Service Status

```bash
# Check if service is running
sudo systemctl status apscheduler.service

# View recent logs
sudo journalctl -u apscheduler.service -f

# View last 50 lines of logs
sudo journalctl -u apscheduler.service -n 50
```

### Step 4: Test the Setup

1. **Check scheduler is running**:
   ```bash
   sudo systemctl status apscheduler.service
   ```
   Should show: `Active: active (running)`

2. **Check logs for scheduler startup**:
   ```bash
   sudo journalctl -u apscheduler.service | grep "Scheduler started"
   ```
   Should show: `APScheduler started successfully`

3. **Verify jobs are scheduled**:
   ```bash
   sudo journalctl -u apscheduler.service | grep "Scheduled.*active reports"
   ```

## Service Management Commands

```bash
# Start the scheduler
sudo systemctl start apscheduler.service

# Stop the scheduler
sudo systemctl stop apscheduler.service

# Restart the scheduler
sudo systemctl restart apscheduler.service

# Check status
sudo systemctl status apscheduler.service

# View live logs
sudo journalctl -u apscheduler.service -f

# View logs from last hour
sudo journalctl -u apscheduler.service --since "1 hour ago"
```

## Troubleshooting

### Service won't start

1. **Check service status**:
   ```bash
   sudo systemctl status apscheduler.service
   ```

2. **Check logs for errors**:
   ```bash
   sudo journalctl -u apscheduler.service -n 100
   ```

3. **Verify paths are correct**:
   ```bash
   # Check if virtual environment exists
   ls -la /home/ubuntu/zipeline_env/bin/python
   
   # Check if manage.py exists
   ls -la /home/ubuntu/zipeline_mcp_platform/manage.py
   ```

4. **Test command manually**:
   ```bash
   cd /home/ubuntu/zipeline_mcp_platform
   source /home/ubuntu/zipeline_env/bin/activate
   python manage.py run_scheduler
   ```

### Scheduler not scheduling jobs

1. **Check if reports are active**:
   - Access Django admin or API to verify `ScheduledReport` objects have `is_active=True`

2. **Check scheduler logs**:
   ```bash
   sudo journalctl -u apscheduler.service | grep -i "scheduled\|error"
   ```

3. **Verify database connection**:
   - Ensure the scheduler can connect to your database
   - Check database credentials in Django settings

### Multiple scheduler instances

If you see multiple scheduler processes:

1. **Stop all instances**:
   ```bash
   sudo systemctl stop apscheduler.service
   pkill -f "run_scheduler"
   ```

2. **Verify only systemd service is running**:
   ```bash
   ps aux | grep run_scheduler
   ```
   Should show only one process (the systemd service)

3. **Restart the service**:
   ```bash
   sudo systemctl restart apscheduler.service
   ```

## Development vs Production

### Development (Local)
- Scheduler starts automatically with `python manage.py runserver`
- No systemd service needed
- Works out of the box

### Production (EC2)
- Scheduler runs as separate systemd service
- Gunicorn workers don't start scheduler
- More reliable and easier to monitor

## Monitoring

### Check if scheduler is running:
```bash
sudo systemctl is-active apscheduler.service
```

### Monitor scheduler health:
```bash
# Watch logs in real-time
sudo journalctl -u apscheduler.service -f

# Check for errors
sudo journalctl -u apscheduler.service --since "1 hour ago" | grep -i error
```

### Set up log rotation (optional):
Create `/etc/logrotate.d/apscheduler`:
```
/var/log/apscheduler.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
}
```

## Notes

- The scheduler service is independent of Gunicorn
- If Gunicorn restarts, the scheduler continues running
- If scheduler restarts, it will reload all active reports automatically
- The service is configured to auto-restart on failure (RestartSec=10)
- All logs go to systemd journal (view with `journalctl`)

## After Deployment

1. ✅ Verify scheduler service is running
2. ✅ Check logs show "Scheduler started successfully"
3. ✅ Verify active reports are scheduled
4. ✅ Test a scheduled report execution
5. ✅ Monitor logs for any errors

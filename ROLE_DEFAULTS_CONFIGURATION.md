# Role Default Integrations Configuration Guide

## Overview

This document explains how default integrations are assigned to API keys based on their role, and where to make changes in the future.

---

## Current Default Configuration

### Basic Role
**Default Integrations:**
- Google Ads (`google_ads`)
- Google Analytics (`google_analytics`)
- Google Search Console (`google_search_console`)
- Facebook Ads / Meta (`facebook_ads`)

### Premium Role
**Default Integrations:**
- **ALL integrations** (automatic access to everything)

### Admin Role
**Default Integrations:**
- **ALL integrations** (automatic access to everything)

### Custom Role
**Default Integrations:**
- None (must be set manually in Django admin)

---

## Where to Make Changes

### 1. **Change Default Integrations for a Role**

**File**: `accounts/models.py`

**Location**: Look for the `ROLE_DEFAULT_INTEGRATIONS` dictionary (around line 25-45)

**Example - To add Slack to Basic role:**
```python
ROLE_DEFAULT_INTEGRATIONS = {
    'basic': [
        'google_ads',
        'google_analytics',
        'google_search_console',
        'facebook_ads',
        'slack',  # <-- Add this line
    ],
    'premium': [
        # ... existing code
    ],
    # ... rest of the code
}
```

**What happens:**
- New API keys with `basic` role will automatically get Slack access
- Existing API keys are NOT automatically updated (see migration section below)

---

### 2. **Change Premium/Admin Role Behavior**

**File**: `accounts/models.py`

**Location**: Look for the `has_integration_access` method (around line 60-75)

**Current code:**
```python
def has_integration_access(self, integration_name):
    # Admin and Premium roles have access to all integrations
    if self.role in ['admin', 'premium']:
        return True
    # ... rest of the code
}
```

**To change which roles get all access:**
- Modify the list: `if self.role in ['admin', 'premium', 'your_new_role']:`

---

### 3. **Update Existing API Keys with New Defaults**

After changing defaults, you may want to update existing API keys. You have two options:

#### Option A: Create a New Migration (Recommended)

**File**: Create `accounts/migrations/000X_update_default_integrations.py`

**Template:**
```python
from django.db import migrations

def update_default_integrations(apps, schema_editor):
    ZipelineApiKey = apps.get_model('accounts', 'ZipelineApiKey')
    Integration = apps.get_model('accounts', 'Integration')
    
    # Define new defaults
    new_basic_integrations = [
        'google_ads',
        'google_analytics',
        'google_search_console',
        'facebook_ads',
        'slack',  # New addition
    ]
    
    basic_integration_objs = Integration.objects.filter(
        name__in=new_basic_integrations,
        is_active=True
    )
    
    # Update all basic role keys (or only those without custom settings)
    basic_keys = ZipelineApiKey.objects.filter(role='basic')
    for key in basic_keys:
        # Option 1: Force update all basic keys
        key.allowed_integrations.set(basic_integration_objs)
        
        # Option 2: Only update keys that haven't been customized
        # (if you want to preserve manually configured keys)
        # if not key.allowed_integrations.exists():
        #     key.allowed_integrations.set(basic_integration_objs)

def reverse_update(apps, schema_editor):
    pass

class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '000X_previous_migration'),  # Update this
    ]
    operations = [
        migrations.RunPython(update_default_integrations, reverse_update),
    ]
```

**Run migration:**
```bash
python manage.py migrate accounts
```

#### Option B: Use Django Admin or Management Command

Manually update in Django admin, or create a management command to update existing keys.

---

### 4. **Add a New Role with Defaults**

**Step 1**: Add role to `ROLE_CHOICES` in `accounts/models.py`
```python
ROLE_CHOICES = [
    ('admin', 'Admin'),
    ('premium', 'Premium'),
    ('basic', 'Basic'),
    ('custom', 'Custom'),
    ('enterprise', 'Enterprise'),  # <-- New role
]
```

**Step 2**: Add defaults to `ROLE_DEFAULT_INTEGRATIONS` in `accounts/models.py`
```python
ROLE_DEFAULT_INTEGRATIONS = {
    'basic': [...],
    'premium': [...],
    'enterprise': [  # <-- New role defaults
        'google_ads',
        'google_analytics',
        'slack',
        'hubspot_crm',
    ],
    # ... rest
}
```

**Step 3**: Update `has_integration_access` if needed (if new role should have all access)

**Step 4**: Create and run migration
```bash
python manage.py makemigrations accounts
python manage.py migrate accounts
```

---

## How It Works

### Automatic Assignment Flow

1. **When API key is created:**
   - `save()` method is called
   - If it's a new key (`is_new = True`) and has no integrations
   - `assign_default_integrations()` is called
   - Default integrations are assigned based on role

2. **When role is changed:**
   - `save()` method detects role change
   - If no integrations are currently set
   - `assign_default_integrations()` assigns new defaults

3. **Access Check:**
   - `has_integration_access()` checks:
     - Admin/Premium → Always returns `True` (all access)
     - Other roles → Checks if integration is in `allowed_integrations`

### Important Notes

- **Premium and Admin roles** don't need integrations in `allowed_integrations` - they get automatic access
- **Basic role** gets default integrations automatically assigned
- **Custom role** has no defaults - must be set manually
- **Existing API keys** are NOT automatically updated when you change defaults (use migration)

---

## Testing Changes

After making changes:

1. **Test new API key creation:**
   ```python
   from accounts.models import ZipelineApiKey, Integration
   from django.contrib.auth.models import User
   
   user = User.objects.first()
   new_key = ZipelineApiKey.objects.create(user=user, role='basic')
   print(new_key.allowed_integrations.all())  # Should show default integrations
   ```

2. **Test access check:**
   ```python
   key = ZipelineApiKey.objects.first()
   print(key.has_integration_access('google_ads'))  # Should return True/False
   ```

3. **Test via API:**
   ```bash
   curl -H "X-API-KEY: your-key" http://localhost:8000/api/accounts/api-key-access/
   ```

---

## Quick Reference

| File | Purpose | What to Change |
|------|---------|----------------|
| `accounts/models.py` | Default integrations dictionary | `ROLE_DEFAULT_INTEGRATIONS` |
| `accounts/models.py` | Access check logic | `has_integration_access()` method |
| `accounts/models.py` | Auto-assignment logic | `assign_default_integrations()` method |
| `accounts/migrations/` | Update existing keys | Create new migration file |

---

## Example: Adding LinkedIn Ads to Basic Role

1. **Edit `accounts/models.py`:**
   ```python
   ROLE_DEFAULT_INTEGRATIONS = {
       'basic': [
           'google_ads',
           'google_analytics',
           'google_search_console',
           'facebook_ads',
           'linkedin_ads',  # <-- Add this
       ],
       # ... rest
   }
   ```

2. **Create migration** (if you want to update existing keys):
   ```bash
   python manage.py makemigrations accounts
   # Edit the migration to update existing basic keys
   python manage.py migrate accounts
   ```

3. **Test:**
   - Create a new basic API key → Should have LinkedIn Ads access
   - Check existing basic keys → May need migration to update

---

## Summary

- **To change defaults**: Edit `ROLE_DEFAULT_INTEGRATIONS` in `accounts/models.py`
- **To update existing keys**: Create a migration
- **Premium/Admin**: Automatically get all access (no need to set integrations)
- **New API keys**: Automatically get defaults based on role
- **Existing keys**: Only updated if you create a migration


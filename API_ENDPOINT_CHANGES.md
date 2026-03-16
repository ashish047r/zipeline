# API Endpoint Changes - Role-Based Permissions

## Summary

All API key-based endpoints now check if the API key has permission to access the specific integration before allowing the request. **One new endpoint was created** to check API key access information. Existing endpoints now return `403 Forbidden` if the API key doesn't have access.

---

## New Endpoint

### **Get API Key Access Information**
- **Endpoint**: `GET /api/accounts/api-key-access/`
- **Header**: `X-API-KEY: <api-key>` (or `x-api-key`)
- **Description**: Returns the API key's role, allowed integrations, and access information
- **Response (200)**:
  ```json
  {
    "api_key": "a1b2c3d4...x9y0z1",
    "role": "premium",
    "has_all_access": false,
    "user": {
      "username": "testuser",
      "email": "test@example.com"
    },
    "allowed_integrations": [
      {
        "name": "google_ads",
        "display_name": "Google Ads"
      },
      {
        "name": "google_analytics",
        "display_name": "Google Analytics"
      }
    ],
    "all_available_integrations": [
      {
        "name": "google_ads",
        "display_name": "Google Ads",
        "has_access": true
      },
      {
        "name": "google_analytics",
        "display_name": "Google Analytics",
        "has_access": true
      },
      {
        "name": "slack",
        "display_name": "Slack",
        "has_access": false
      }
    ],
    "created_at": "2025-01-15T10:30:00Z",
    "updated_at": "2025-01-15T10:30:00Z"
  }
  ```
- **Response (401)**: `{"error": "Invalid API key"}` or `{"error": "API key missing. Please provide X-API-KEY header."}`

**Example Usage**:
```bash
curl -H "X-API-KEY: your-api-key" http://localhost:8000/api/accounts/api-key-access/
```

---

## Modified Endpoints

### 1. **Google Ads**
- **Endpoint**: `GET /api/google-ads/get-credentials/`
- **Header**: `X-API-KEY: <api-key>`
- **Change**: Now checks if API key has `google_ads` integration access
- **New Response (403)**: 
  ```json
  {
    "error": "API key does not have access to Google Ads integration"
  }
  ```

### 2. **Google Analytics**
- **Endpoint**: `GET /api/google-analytics/get-credentials/`
- **Header**: `X-API-KEY: <api-key>`
- **Change**: Now checks if API key has `google_analytics` integration access
- **New Response (403)**: 
  ```json
  {
    "error": "API key does not have access to Google Analytics integration"
  }
  ```

### 3. **Google Search Console**
- **Endpoint**: `GET /api/google-search-console/get-credentials/`
- **Header**: `X-API-KEY: <api-key>`
- **Change**: Now checks if API key has `google_search_console` integration access
- **New Response (403)**: 
  ```json
  {
    "error": "API key does not have access to Google Search Console integration"
  }
  ```

### 4. **Facebook Ads**
- **Endpoint**: `GET /api/facebook-ads/get-credentials/`
- **Header**: `X-API-KEY: <api-key>`
- **Change**: Now checks if API key has `facebook_ads` integration access
- **New Response (403)**: 
  ```json
  {
    "error": "API key does not have access to Facebook Ads integration"
  }
  ```

### 5. **LinkedIn Ads**
- **Endpoint**: `GET /api/linkedin-ads/get-credentials/`
- **Header**: `X-API-KEY: <api-key>`
- **Change**: Now checks if API key has `linkedin_ads` integration access
- **New Response (403)**: 
  ```json
  {
    "error": "API key does not have access to LinkedIn Ads integration"
  }
  ```

### 6. **HubSpot CRM**
- **Endpoint**: `GET /api/hubspot-crm/get-credentials/`
- **Header**: `X-API-KEY: <api-key>`
- **Change**: Now checks if API key has `hubspot_crm` integration access
- **New Response (403)**: 
  ```json
  {
    "error": "API key does not have access to HubSpot CRM integration"
  }
  ```

### 7. **Slack**
- **Endpoint**: `GET /api/slack/get-credentials/`
- **Header**: `X-API-KEY: <api-key>`
- **Change**: Now checks if API key has `slack` integration access
- **New Response (403)**: 
  ```json
  {
    "error": "API key does not have access to Slack integration"
  }
  ```

### 8. **Chat Integration**
All chat endpoints now check for `chat` integration access:

- **Create Thread**: `GET /api/chat/sessions/create/`
  - **Header**: `x-api-key: <api-key>`
  
- **Delete Thread**: `DELETE /api/chat/sessions/create/`
  - **Header**: `x-api-key: <api-key>`
  - **Query/Body**: `thread_id=<uuid>`
  
- **List Messages**: `GET /api/chat/sessions/<session_id>/messages/`
  - **Header**: `x-api-key: <api-key>`
  
- **Create Message**: `POST /api/chat/sessions/<session_id>/messages/`
  - **Header**: `x-api-key: <api-key>`
  
- **List Threads**: `GET /api/chat/sessions/list/`
  - **Header**: `x-api-key: <api-key>`

- **New Response (403)**: 
  ```json
  {
    "error": "API key does not have access to Chat integration"
  }
  ```

---

## How to Test/Seed the Changes

### Step 1: Run Migrations

```bash
python manage.py migrate accounts
```

This will:
- Create the `Integration` model
- Add `role` and `allowed_integrations` fields to `ZipelineApiKey`
- Populate integrations: google_ads, google_analytics, google_search_console, facebook_ads, linkedin_ads, hubspot_crm, slack, chat

### Step 2: Configure API Keys in Django Admin

1. **Access Django Admin**: `http://localhost:8000/admin/` (or your domain)

2. **View Integrations**: 
   - Go to `Accounts → Integrations`
   - You should see 8 integrations pre-populated

3. **Configure API Key Permissions**:
   - Go to `Accounts → Zipeline API Keys`
   - Select an API key to edit
   - Set the **Role**:
     - `admin` - Has access to ALL integrations (no need to select integrations)
     - `premium` - Select specific integrations
     - `basic` - Select specific integrations
     - `custom` - Select specific integrations
   - Select **Allowed Integrations** from the list (only needed for non-admin roles)
   - Save

### Step 3: Check Your API Key Access

First, check what access your API key has:

```bash
# Check API key access
curl -H "X-API-KEY: your-api-key" http://localhost:8000/api/accounts/api-key-access/
```

This will show you:
- Your API key's role
- Which integrations you have access to
- All available integrations and whether you have access to each

### Step 4: Test the Endpoints

#### Test Case 1: Check API Key Access

```bash
# First, check what access your API key has
API_KEY="your-api-key"
curl -H "X-API-KEY: $API_KEY" http://localhost:8000/api/accounts/api-key-access/
```

#### Test Case 2: API Key with Admin Role (Should Work for All)

```bash
# Get an admin API key
API_KEY="your-admin-api-key"

# Test Google Ads (should work)
curl -H "X-API-KEY: $API_KEY" http://localhost:8000/api/google-ads/get-credentials/

# Test Slack (should work)
curl -H "X-API-KEY: $API_KEY" http://localhost:8000/api/slack/get-credentials/

# Test Chat (should work)
curl -H "x-api-key: $API_KEY" http://localhost:8000/api/chat/sessions/create/
```

#### Test Case 3: API Key with Limited Access (Should Work Only for Selected)

```bash
# Get a limited API key (e.g., only has google_ads access)
API_KEY="your-limited-api-key"

# Test Google Ads (should work - has access)
curl -H "X-API-KEY: $API_KEY" http://localhost:8000/api/google-ads/get-credentials/

# Test Slack (should return 403 - no access)
curl -H "X-API-KEY: $API_KEY" http://localhost:8000/api/slack/get-credentials/
# Expected: {"error": "API key does not have access to Slack integration"}

# Test Chat (should return 403 - no access)
curl -H "x-api-key: $API_KEY" http://localhost:8000/api/chat/sessions/create/
# Expected: {"error": "API key does not have access to Chat integration"}
```

#### Test Case 4: API Key with No Integrations (Should Fail for All)

```bash
# Get an API key with no integrations assigned
API_KEY="your-empty-api-key"

# All requests should return 403
curl -H "X-API-KEY: $API_KEY" http://localhost:8000/api/google-ads/get-credentials/
# Expected: {"error": "API key does not have access to Google Ads integration"}
```

### Step 5: Seed Test Data (Optional)

You can create a Python script to seed test data:

```python
# seed_api_keys.py
from django.contrib.auth.models import User
from accounts.models import ZipelineApiKey, Integration

# Get or create a test user
user, _ = User.objects.get_or_create(username='testuser', defaults={'email': 'test@example.com'})

# Get integrations
google_ads = Integration.objects.get(name='google_ads')
slack = Integration.objects.get(name='slack')
chat = Integration.objects.get(name='chat')

# Create admin API key
admin_key = ZipelineApiKey.objects.create(user=user, role='admin')
print(f"Admin API Key: {admin_key.api_key}")

# Create limited API key (only Google Ads)
limited_key = ZipelineApiKey.objects.create(user=user, role='basic')
limited_key.allowed_integrations.add(google_ads)
print(f"Limited API Key (Google Ads only): {limited_key.api_key}")

# Create another limited API key (Slack + Chat)
slack_chat_key = ZipelineApiKey.objects.create(user=user, role='premium')
slack_chat_key.allowed_integrations.add(slack, chat)
print(f"Premium API Key (Slack + Chat): {slack_chat_key.api_key}")

# Create empty API key (no integrations)
empty_key = ZipelineApiKey.objects.create(user=user, role='basic')
print(f"Empty API Key (no integrations): {empty_key.api_key}")
```

Run it:
```bash
python manage.py shell < seed_api_keys.py
```

---

## Integration Names Reference

When configuring API keys, use these exact integration names:

- `google_ads`
- `google_analytics`
- `google_search_console`
- `facebook_ads`
- `linkedin_ads`
- `hubspot_crm`
- `slack`
- `chat`

---

## Backward Compatibility

- **Existing API keys** will default to `role='basic'` with **no integrations assigned**
- They will need to be configured in Django admin to work
- **Admin role** automatically grants access to all integrations (no need to select them)

---

## Quick Testing Checklist

- [ ] Run migrations: `python manage.py migrate accounts`
- [ ] Verify integrations exist in admin: `/admin/accounts/integration/`
- [ ] **Check API key access**: `GET /api/accounts/api-key-access/` with your API key
- [ ] Create/update an API key with admin role
- [ ] Test admin API key on all endpoints (should all work)
- [ ] Create/update an API key with limited integrations
- [ ] Test limited API key on allowed integration (should work)
- [ ] Test limited API key on non-allowed integration (should return 403)
- [ ] Test API key with no integrations (should return 403 for all)

---

## Troubleshooting

### Issue: "API key does not have access" even though I selected integrations

**Solution**: 
1. Make sure you saved the API key after selecting integrations
2. Check the role - if it's `admin`, you don't need to select integrations
3. Verify the integration name matches exactly (case-sensitive)

### Issue: All API keys return 403

**Solution**:
1. Check if migrations ran successfully
2. Verify integrations exist: `Integration.objects.all()`
3. Make sure API keys have integrations assigned or role is `admin`

### Issue: Migration fails

**Solution**:
1. Check the migration file for syntax errors
2. Make sure `django.utils.timezone` is imported
3. Try running: `python manage.py migrate accounts --fake-initial` (if needed)


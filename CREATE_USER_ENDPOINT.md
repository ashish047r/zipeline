# Create User with API Key Endpoint

## Overview

This endpoint allows you to create a new user account with just an email address. The system will:
- Create a user with the email as username
- Generate a secure random password
- Create a ZipelineApiKey with **basic role** (automatically gets default integrations)
- Return the username, password, and API key

---

## Endpoint Details

**URL**: `POST /api/accounts/create-user/`

**Authentication**: None required (public endpoint)

**Content-Type**: `application/json`

---

## Request

### Headers
```
Content-Type: application/json
```

### Body
```json
{
  "email": "user@example.com"
}
```

### Parameters
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| email | string | Yes | Valid email address (will be used as username) |

---

## Response

### Success Response (201 Created)
```json
{
  "message": "User created successfully",
  "username": "user@example.com",
  "email": "user@example.com",
  "password": "aB3$kL9mN2pQ5rS",
  "api_key": "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6",
  "role": "basic",
  "has_api_key": true
}
```

### Error Responses

#### 400 Bad Request - Missing Email
```json
{
  "error": "Email is required"
}
```

#### 400 Bad Request - Invalid Email Format
```json
{
  "error": "Invalid email format"
}
```

#### 400 Bad Request - User Already Exists
```json
{
  "error": "User with this email already exists"
}
```

#### 500 Internal Server Error
```json
{
  "error": "Failed to create user: <error details>"
}
```

---

## Example Usage

### cURL
```bash
curl -X POST http://localhost:8000/api/accounts/create-user/ \
  -H "Content-Type: application/json" \
  -d '{"email": "newuser@example.com"}'
```

### Python (requests)
```python
import requests

url = "http://localhost:8000/api/accounts/create-user/"
data = {
    "email": "newuser@example.com"
}

response = requests.post(url, json=data)
result = response.json()

print(f"Username: {result['username']}")
print(f"Password: {result['password']}")
print(f"API Key: {result['api_key']}")
```

### JavaScript (fetch)
```javascript
fetch('http://localhost:8000/api/accounts/create-user/', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    email: 'newuser@example.com'
  })
})
.then(response => response.json())
.then(data => {
  console.log('Username:', data.username);
  console.log('Password:', data.password);
  console.log('API Key:', data.api_key);
});
```

---

## What Happens Automatically

1. **User Creation**:
   - Username = Email address
   - Password = Randomly generated (16 characters)
   - Account is automatically activated (`is_active=True`)

2. **API Key Creation**:
   - Role = `basic`
   - Automatically gets default integrations:
     - Google Ads
     - Google Analytics
     - Google Search Console
     - Facebook Ads (Meta)

3. **Default Integrations**:
   - The API key automatically gets access to the 4 basic integrations
   - No manual configuration needed

---

## Security Notes

⚠️ **Important**: 
- The password is returned in the response - make sure to store it securely
- The API key is returned in the response - store it securely
- This endpoint is public (no authentication required) - consider adding rate limiting or IP restrictions in production

---

## Testing

### Test with cURL
```bash
# Create a new user
curl -X POST http://localhost:8000/api/accounts/create-user/ \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com"}'

# Expected response:
# {
#   "message": "User created successfully",
#   "username": "test@example.com",
#   "email": "test@example.com",
#   "password": "randomly_generated_password",
#   "api_key": "generated_api_key",
#   "role": "basic",
#   "has_api_key": true
# }
```

### Verify API Key Access
```bash
# Check the API key access
curl -H "X-API-KEY: <api_key_from_response>" \
  http://localhost:8000/api/accounts/api-key-access/

# Should show basic role with 4 default integrations
```

---

## Integration with Other Endpoints

After creating a user, you can:

1. **Login with the credentials**:
   ```bash
   POST /api/accounts/login/
   {
     "username": "user@example.com",
     "password": "<returned_password>"
   }
   ```

2. **Use the API key**:
   ```bash
   GET /api/google-ads/get-credentials/
   Header: X-API-KEY: <returned_api_key>
   ```

3. **Check API key access**:
   ```bash
   GET /api/accounts/api-key-access/
   Header: X-API-KEY: <returned_api_key>
   ```

---

## Code Location

- **View**: `accounts/views.py` - `CreateUserWithApiKeyView` class (line ~325)
- **URL**: `accounts/urls.py` - `path('create-user/', ...)` (line ~18)

---

## Notes

- Email is used as both username and email
- Password is 16 characters with letters, numbers, and special characters
- User account is automatically activated
- API key has `basic` role with default integrations
- If user creation fails, any partial data is cleaned up


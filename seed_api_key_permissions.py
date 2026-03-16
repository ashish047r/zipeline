"""
Seed script to create test API keys with different permission configurations.
Run with: python manage.py shell < seed_api_key_permissions.py
Or: python manage.py shell, then copy-paste this code
"""

from django.contrib.auth.models import User
from accounts.models import ZipelineApiKey, Integration

def seed_test_data():
    print("=" * 60)
    print("Seeding API Key Permissions Test Data")
    print("=" * 60)
    
    # Get or create a test user
    user, created = User.objects.get_or_create(
        username='testuser',
        defaults={
            'email': 'test@example.com',
            'is_active': True
        }
    )
    if created:
        user.set_password('testpass123')
        user.save()
        print(f"✓ Created test user: {user.username}")
    else:
        print(f"✓ Using existing test user: {user.username}")
    
    # Verify integrations exist
    integrations = Integration.objects.all()
    if not integrations.exists():
        print("⚠ WARNING: No integrations found! Run migrations first:")
        print("   python manage.py migrate accounts")
        return
    
    print(f"\n✓ Found {integrations.count()} integrations")
    
    # Get specific integrations
    google_ads = Integration.objects.filter(name='google_ads').first()
    google_analytics = Integration.objects.filter(name='google_analytics').first()
    slack = Integration.objects.filter(name='slack').first()
    chat = Integration.objects.filter(name='chat').first()
    facebook_ads = Integration.objects.filter(name='facebook_ads').first()
    
    # Clean up existing test keys (optional - comment out if you want to keep them)
    # ZipelineApiKey.objects.filter(user=user).delete()
    # print("\n✓ Cleaned up existing test API keys")
    
    print("\n" + "=" * 60)
    print("Creating Test API Keys")
    print("=" * 60)
    
    # 1. Admin API Key (access to ALL integrations)
    admin_key, created = ZipelineApiKey.objects.get_or_create(
        user=user,
        role='admin',
        defaults={}
    )
    if created:
        print(f"\n✓ Created ADMIN API Key:")
    else:
        print(f"\n✓ Using existing ADMIN API Key:")
    print(f"   API Key: {admin_key.api_key}")
    print(f"   Role: {admin_key.role}")
    print(f"   Access: ALL integrations (admin role)")
    
    # 2. Premium API Key (Google Ads + Google Analytics)
    premium_key, created = ZipelineApiKey.objects.get_or_create(
        user=user,
        role='premium',
        defaults={}
    )
    if created:
        premium_key.allowed_integrations.set([google_ads, google_analytics])
        print(f"\n✓ Created PREMIUM API Key:")
    else:
        premium_key.allowed_integrations.set([google_ads, google_analytics])
        print(f"\n✓ Updated PREMIUM API Key:")
    print(f"   API Key: {premium_key.api_key}")
    print(f"   Role: {premium_key.role}")
    print(f"   Access: Google Ads, Google Analytics")
    
    # 3. Basic API Key (Slack + Chat only)
    basic_key, created = ZipelineApiKey.objects.get_or_create(
        user=user,
        role='basic',
        defaults={}
    )
    if created:
        basic_key.allowed_integrations.set([slack, chat])
        print(f"\n✓ Created BASIC API Key:")
    else:
        basic_key.allowed_integrations.set([slack, chat])
        print(f"\n✓ Updated BASIC API Key:")
    print(f"   API Key: {basic_key.api_key}")
    print(f"   Role: {basic_key.role}")
    print(f"   Access: Slack, Chat")
    
    # 4. Custom API Key (Facebook Ads only)
    custom_key, created = ZipelineApiKey.objects.get_or_create(
        user=user,
        role='custom',
        defaults={}
    )
    if created:
        custom_key.allowed_integrations.set([facebook_ads])
        print(f"\n✓ Created CUSTOM API Key:")
    else:
        custom_key.allowed_integrations.set([facebook_ads])
        print(f"\n✓ Updated CUSTOM API Key:")
    print(f"   API Key: {custom_key.api_key}")
    print(f"   Role: {custom_key.role}")
    print(f"   Access: Facebook Ads")
    
    # 5. Empty API Key (no integrations - should fail all requests)
    empty_key, created = ZipelineApiKey.objects.get_or_create(
        user=user,
        role='basic',
        defaults={}
    )
    # Find a key that doesn't have integrations
    empty_keys = ZipelineApiKey.objects.filter(
        user=user,
        role='basic'
    ).exclude(id__in=[basic_key.id])
    
    if empty_keys.exists():
        empty_key = empty_keys.first()
        empty_key.allowed_integrations.clear()
        print(f"\n✓ Using existing EMPTY API Key:")
    else:
        empty_key = ZipelineApiKey.objects.create(user=user, role='basic')
        print(f"\n✓ Created EMPTY API Key:")
    print(f"   API Key: {empty_key.api_key}")
    print(f"   Role: {empty_key.role}")
    print(f"   Access: NONE (should return 403 for all endpoints)")
    
    print("\n" + "=" * 60)
    print("Test API Keys Summary")
    print("=" * 60)
    print("\nCopy these API keys to test:")
    print(f"\n1. ADMIN (all access):")
    print(f"   {admin_key.api_key}")
    print(f"\n2. PREMIUM (Google Ads + Analytics):")
    print(f"   {premium_key.api_key}")
    print(f"\n3. BASIC (Slack + Chat):")
    print(f"   {basic_key.api_key}")
    print(f"\n4. CUSTOM (Facebook Ads):")
    print(f"   {custom_key.api_key}")
    print(f"\n5. EMPTY (no access):")
    print(f"   {empty_key.api_key}")
    
    print("\n" + "=" * 60)
    print("Quick Test Commands")
    print("=" * 60)
    print("\n# Test Admin Key (should work for all):")
    print(f'curl -H "X-API-KEY: {admin_key.api_key}" http://localhost:8000/api/google-ads/get-credentials/')
    print(f'curl -H "X-API-KEY: {admin_key.api_key}" http://localhost:8000/api/slack/get-credentials/')
    
    print("\n# Test Premium Key (should work for Google Ads, fail for Slack):")
    print(f'curl -H "X-API-KEY: {premium_key.api_key}" http://localhost:8000/api/google-ads/get-credentials/')
    print(f'curl -H "X-API-KEY: {premium_key.api_key}" http://localhost:8000/api/slack/get-credentials/')
    
    print("\n# Test Empty Key (should fail for all):")
    print(f'curl -H "X-API-KEY: {empty_key.api_key}" http://localhost:8000/api/google-ads/get-credentials/')
    
    print("\n" + "=" * 60)
    print("✓ Seeding complete!")
    print("=" * 60)

if __name__ == '__main__':
    seed_test_data()


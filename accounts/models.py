import secrets

from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
 
# Integration names constants
INTEGRATION_GOOGLE_ADS = 'google_ads'
INTEGRATION_GOOGLE_ANALYTICS = 'google_analytics'
INTEGRATION_GOOGLE_SEARCH_CONSOLE = 'google_search_console'
INTEGRATION_FACEBOOK_ADS = 'facebook_ads'
INTEGRATION_LINKEDIN_ADS = 'linkedin_ads'
INTEGRATION_HUBSPOT_CRM = 'hubspot_crm'
INTEGRATION_SLACK = 'slack'
INTEGRATION_CHAT = 'chat'
INTEGRATION_GENERAL_FUNCTIONS = 'general_functions'

# Role choices for API keys
ROLE_CHOICES = [
    ('admin', 'Admin'),
    ('premium', 'Premium'),
    ('basic', 'Basic'),
    ('custom', 'Custom'),
]

# Default integrations for each role
# IMPORTANT: To modify default integrations, update these dictionaries
ROLE_DEFAULT_INTEGRATIONS = {
    'basic': [
        'google_ads',
        'google_analytics',
        'google_search_console',
        'linkedin',
        'hubspot',
    ],
    'premium': [
        # Premium gets all integrations - list is for reference only
        # Actual check is done in has_integration_access method
        'google_ads',
        'google_analytics',
        'google_search_console',
        'facebook',
        'linkedin',
        'hubspot',
        'slack',
        'chat',
    ],
    'admin': [
        # Admin gets all integrations automatically
        # No need to specify here
    ],
    'custom': [
        # Custom role has no defaults - must be set manually
    ],
}

# Create your models here.
class Integration(models.Model):
    """Model to represent available integrations"""
    name = models.CharField(max_length=50, unique=True, help_text="Unique identifier for the integration (e.g., 'google_ads')")
    display_name = models.CharField(max_length=100, help_text="Human-readable name (e.g., 'Google Ads')")
    is_active = models.BooleanField(default=True, help_text="Whether this integration is currently available")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_name']

    def __str__(self):
        return self.display_name


class ZipelineApiKey(models.Model): 
    user = models.ForeignKey(User, on_delete=models.CASCADE, default=None, null=True, blank=True)
    api_key = models.CharField(max_length=32, unique=True, editable=True, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='basic', help_text="Role type for this API key")
    allowed_integrations = models.ManyToManyField(
        Integration, 
        blank=True,
        help_text="Integrations this API key can access. Leave empty for role-based access."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def has_integration_access(self, integration_name):
        """
        Check if this API key has access to a specific integration.
        Returns True if:
        - Admin role (has access to all)
        - Premium role (has access to all)
        - Integration is in allowed_integrations
        """
        # Admin and Premium roles have access to all integrations
        if self.role in ['admin', 'premium']:
            return True
        
        try:
            integration = Integration.objects.get(name=integration_name, is_active=True)
            return self.allowed_integrations.filter(id=integration.id).exists()
        except Integration.DoesNotExist:
            return False
    
    def get_default_integrations_for_role(self):
        """
        Get default integrations for the current role.
        Returns Integration objects that should be assigned by default.
        """
        if self.role not in ROLE_DEFAULT_INTEGRATIONS:
            return Integration.objects.none()
        
        integration_names = ROLE_DEFAULT_INTEGRATIONS.get(self.role, [])
        if not integration_names:
            return Integration.objects.none()
        
        return Integration.objects.filter(name__in=integration_names, is_active=True)
    
    def assign_default_integrations(self):
        """
        Assign default integrations based on the role.
        Only assigns if no integrations are currently assigned.
        """
        # Don't override if integrations are already set
        if self.allowed_integrations.exists():
            return
        
        # Don't assign defaults for admin or premium (they get all access automatically)
        if self.role in ['admin', 'premium']:
            return
        
        # Get default integrations for this role
        default_integrations = self.get_default_integrations_for_role()
        if default_integrations.exists():
            self.allowed_integrations.set(default_integrations)

    def save(self, *args, **kwargs):
        if not self.api_key:
            self.api_key = generate_unique_api_key()
        
        # Check if this is a new object or role is being changed
        is_new = self.pk is None
        role_changed = False
        had_integrations = False
        
        if not is_new:
            try:
                old_instance = ZipelineApiKey.objects.get(pk=self.pk)
                role_changed = old_instance.role != self.role
                had_integrations = old_instance.allowed_integrations.exists()
            except ZipelineApiKey.DoesNotExist:
                pass
        
        super().save(*args, **kwargs)
        
        # Assign default integrations for new API keys or when role changes
        # Only assign if no integrations were previously set
        if (is_new or role_changed) and not had_integrations:
            self.assign_default_integrations()

    def __str__(self):  
        return f"{self.user.username if self.user else 'No User'} - {self.role}"



def generate_unique_api_key():
    while True:
        key = secrets.token_hex(16)  # 32 hex digits
        if not ZipelineApiKey.objects.filter(api_key=key).exists():
            return key

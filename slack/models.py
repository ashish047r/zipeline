from django.db import models
from django.contrib.auth.models import User
 
# Create your models here.
class SlackIntegration(models.Model): 
    user = models.ForeignKey(User, on_delete=models.CASCADE, default=None, null=True, blank=True)
    access_token = models.CharField(max_length=500)
    workspace_id = models.CharField(max_length=500, blank=True)
    workspace_name = models.CharField(max_length=500, blank=True)
    team_id = models.CharField(max_length=500, blank=True)
    bot_user_id = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):  
        return f"{self.workspace_name or 'Slack'} - {self.user.username if self.user else 'No User'}"

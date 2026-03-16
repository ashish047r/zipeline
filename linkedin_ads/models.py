from django.db import models
from django.contrib.auth.models import User
 
# Create your models here.
class LinkedinAdsProject(models.Model): 
    user = models.ForeignKey(User, on_delete=models.CASCADE, default=None, null=True, blank=True)
    refresh_token = models.CharField(max_length=500)
    access_token = models.CharField(max_length=500)
    linkedin_name = models.CharField(max_length=500, blank=True)
    linkedin_id = models.CharField(max_length=500, blank=True)

    def __str__(self):  
        return self.linkedin_name

from django.db import models
from django.contrib.auth.models import User
import uuid


class Thread(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    session_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=True)
    title = models.CharField(max_length=255, blank=True, null=True)
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_pinned', '-updated_at']

    def __str__(self):
        return f"{self.user.username} - {self.title or 'Untitled'} ({self.session_id})"


class Message(models.Model):
    ROLE_CHOICES = [
        ('user', 'User'),
        ('assistant', 'Assistant'),
    ]
    thread = models.ForeignKey(Thread, related_name='messages', on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    
    # Token tracking fields
    # Content-only token count (for backward compatibility and simple cases)
    token_count = models.IntegerField(null=True, blank=True, help_text="Number of tokens in message content only")
    
    # Comprehensive token usage tracking
    input_tokens = models.IntegerField(null=True, blank=True, help_text="Input tokens (including system prompts, context, tool definitions)")
    output_tokens = models.IntegerField(null=True, blank=True, help_text="Output tokens (response content)")
    thinking_tokens = models.IntegerField(null=True, blank=True, help_text="Thinking/reasoning tokens (for models that support it)")
    tool_call_tokens = models.IntegerField(null=True, blank=True, help_text="Tokens used for tool/function calls")
    total_tokens = models.IntegerField(null=True, blank=True, help_text="Total tokens used (input + output + thinking + tool calls)")
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.role} - {self.thread.session_id} - {self.created_at}"


class CustomPrompt(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='custom_prompts')
    title = models.CharField(max_length=255)
    prompt = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.user.username} - {self.title}"


class CompanyContext(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='company_context')
    context = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Company contexts'

    def __str__(self):
        return f"{self.user.username} - Company Context"

from django.contrib import admin

# Register your models here.
from .models import Thread, Message, CustomPrompt, CompanyContext


@admin.register(Thread)
class ThreadAdmin(admin.ModelAdmin):
    list_display = ['session_id', 'user', 'title', 'is_pinned', 'created_at', 'updated_at']
    list_filter = ['is_pinned', 'created_at', 'updated_at']
    search_fields = ['session_id', 'user__username', 'title']
    readonly_fields = ['session_id', 'created_at', 'updated_at']
    date_hierarchy = 'created_at'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'thread', 'role', 'content_preview', 'token_count', 'total_tokens', 'created_at']
    list_filter = ['role', 'created_at']
    search_fields = ['content', 'thread__session_id', 'thread__user__username']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Message Information', {
            'fields': ('thread', 'role', 'content', 'created_at')
        }),
        ('Token Usage', {
            'fields': (
                'token_count',
                ('input_tokens', 'output_tokens'),
                ('thinking_tokens', 'tool_call_tokens'),
                'total_tokens'
            ),
            'classes': ('collapse',)
        }),
    )
    
    def content_preview(self, obj):
        """Show a preview of the message content"""
        if obj.content:
            return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
        return '-'
    content_preview.short_description = 'Content Preview'


@admin.register(CustomPrompt)
class CustomPromptAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'title', 'prompt_preview', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['title', 'prompt', 'user__username']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'created_at'

    def prompt_preview(self, obj):
        """Show a preview of the prompt content"""
        if obj.prompt:
            return obj.prompt[:100] + '...' if len(obj.prompt) > 100 else obj.prompt
        return '-'
    prompt_preview.short_description = 'Prompt Preview'


@admin.register(CompanyContext)
class CompanyContextAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'context_preview', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__username', 'context']
    readonly_fields = ['created_at', 'updated_at']

    def context_preview(self, obj):
        """Show a preview of the company context"""
        if obj.context:
            return obj.context[:100] + '...' if len(obj.context) > 100 else obj.context
        return '-'
    context_preview.short_description = 'Context Preview'
from django.contrib import admin
from .models import ChatHistory


@admin.register(ChatHistory)
class ChatHistoryAdmin(admin.ModelAdmin):
    list_display = ['keyword', 'user_message_preview', 'created_at', 'session_id']
    list_filter = ['keyword', 'created_at']
    search_fields = ['keyword', 'user_message', 'bot_response']
    date_hierarchy = 'created_at'
    
    def user_message_preview(self, obj):
        return obj.user_message[:100] + '...' if len(obj.user_message) > 100 else obj.user_message
    user_message_preview.short_description = 'Message'

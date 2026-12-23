from django.db import models


class ChatHistory(models.Model):
    """Store chat conversations for context and history"""
    keyword = models.CharField(max_length=200, db_index=True)
    user_message = models.TextField()
    bot_response = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    session_id = models.CharField(max_length=100, null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['keyword', '-created_at']),
            models.Index(fields=['session_id', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.keyword} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"

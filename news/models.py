from django.db import models


class NewsArticle(models.Model):
    """
    Model for storing scraped news articles
    """
    keyword = models.CharField(max_length=255, db_index=True)
    title = models.CharField(max_length=500)
    content = models.TextField()
    authors = models.TextField(blank=True)  # JSON string
    publish_date = models.DateTimeField(null=True, blank=True)
    url = models.URLField(max_length=2048, unique=True)
    scraped_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-scraped_at']
        indexes = [
            models.Index(fields=['keyword', '-scraped_at']),
        ]
    
    def __str__(self):
        return f"{self.keyword}: {self.title[:50]}"

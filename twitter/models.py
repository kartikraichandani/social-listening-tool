from django.db import models


class Tweet(models.Model):
    """
    Model for storing scraped tweets
    """
    username = models.CharField(max_length=255, db_index=True)
    tweet_id = models.CharField(max_length=100, unique=True)
    text = models.TextField()
    created_at = models.CharField(max_length=100)
    retweet_count = models.IntegerField(default=0)
    favorite_count = models.IntegerField(default=0)
    reply_count = models.IntegerField(default=0)
    quote_count = models.IntegerField(default=0)
    url = models.URLField(max_length=500)
    scraped_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-scraped_at']
        indexes = [
            models.Index(fields=['username', '-scraped_at']),
        ]
    
    def __str__(self):
        return f"@{self.username}: {self.text[:50]}"

from django.contrib import admin
from .models import Tweet


@admin.register(Tweet)
class TweetAdmin(admin.ModelAdmin):
    list_display = ('username', 'text_preview', 'created_at', 'engagement_total', 'scraped_at')
    list_filter = ('username', 'scraped_at')
    search_fields = ('text', 'username', 'tweet_id')
    readonly_fields = ('scraped_at',)
    date_hierarchy = 'scraped_at'
    
    def text_preview(self, obj):
        return obj.text[:100] + '...' if len(obj.text) > 100 else obj.text
    text_preview.short_description = 'Tweet Text'
    
    def engagement_total(self, obj):
        return obj.retweet_count + obj.favorite_count + obj.reply_count + obj.quote_count
    engagement_total.short_description = 'Total Engagement'

from django.contrib import admin
from .models import NewsArticle


@admin.register(NewsArticle)
class NewsArticleAdmin(admin.ModelAdmin):
    list_display = ('keyword', 'title', 'publish_date', 'scraped_at')
    list_filter = ('keyword', 'scraped_at')
    search_fields = ('title', 'content', 'keyword')
    readonly_fields = ('scraped_at',)
    date_hierarchy = 'scraped_at'

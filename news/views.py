"""
News API Views
Endpoints for scraping Google News and calculating KPIs
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .google_news_selenium_scraper import scrape_google_news
from .kpi_calculator import KPICalculator
from .models import NewsArticle
from datetime import datetime
import json


class SearchNews(APIView):
    """
    Scrape Google News and return articles with KPIs
    
    Endpoint: GET /news/<keyword>/
    
    Returns:
        - articles: List of scraped articles
        - total_count: Total number of articles
        - kpis: All KPI metrics
    """
    
    def get(self, request, keyword):
        try:
            print(f"[API] Scraping news for keyword: {keyword}")
            
            # Scrape Google News (using 5 articles for super-fast demo)
            articles = scrape_google_news(query=keyword, max_articles=5)
            
            if not articles:
                return Response({
                    "error": "No articles found",
                    "total_count": 0
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Calculate KPIs
            kpi_calc = KPICalculator(articles)
            kpis = kpi_calc.get_all_kpis()
            
            # Store in database (optional)
            self._save_to_database(articles, keyword)
            
            # Prepare response
            data = {
                "keyword": keyword,
                "scraped_at": datetime.now().isoformat(),
                "articles": articles,
                "total_count": len(articles),
                "kpis": kpis
            }
            
            print(f"[API] Successfully scraped {len(articles)} articles")
            return Response(data, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"[API ERROR] {str(e)}")
            return Response({
                "error": f"Failed to scrape data: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _save_to_database(self, articles, keyword):
        """Save articles to database"""
        try:
            for article in articles:
                NewsArticle.objects.update_or_create(
                    url=article['url'],
                    defaults={
                        'keyword': keyword,
                        'title': article.get('title', ''),
                        'content': article.get('content', ''),
                        'authors': json.dumps(article.get('authors', [])),
                        'publish_date': article.get('publish_date'),
                        'scraped_at': datetime.now()
                    }
                )
        except Exception as e:
            print(f"[DB ERROR] {str(e)}")


class ViewStoredNews(APIView):
    """
    View stored news articles from database (INSTANT - no scraping)
    
    Endpoint: GET /news/view/<keyword>/
    
    Returns:
        Stored articles with KPIs from database
    """
    
    def get(self, request, keyword):
        try:
            print(f"[API] Fetching stored articles for: {keyword}")
            
            # Fetch articles from database
            db_articles = NewsArticle.objects.filter(keyword=keyword).values(
                'title', 'content', 'publish_date', 'url', 'authors', 'scraped_at'
            )
            
            if not db_articles:
                return Response({
                    "error": f"No stored articles found for '{keyword}'. Try scraping first: /news/{keyword}/",
                    "total_count": 0
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Convert to list for KPI calculation
            articles = list(db_articles)
            
            # Calculate KPIs
            kpi_calc = KPICalculator(articles)
            kpis = kpi_calc.get_all_kpis()
            
            return Response({
                "keyword": keyword,
                "source": "database",
                "total_count": len(articles),
                "articles": articles,
                "kpis": kpis
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"[API ERROR] {str(e)}")
            return Response({
                "error": f"Failed to fetch data: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GetKPIs(APIView):
    """
    Get KPIs for a specific keyword from database
    
    Endpoint: GET /news/kpis/<keyword>/
    
    Returns:
        All KPI metrics for stored articles
    """
    
    def get(self, request, keyword):
        try:
            # Fetch articles from database
            db_articles = NewsArticle.objects.filter(keyword=keyword).values(
                'title', 'content', 'publish_date', 'url', 'authors'
            )
            
            articles = list(db_articles)
            
            if not articles:
                return Response({
                    "error": f"No articles found for keyword: {keyword}",
                    "total_count": 0
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Calculate KPIs
            kpi_calc = KPICalculator(articles)
            kpis = kpi_calc.get_all_kpis()
            
            data = {
                "keyword": keyword,
                "total_count": len(articles),
                "kpis": kpis
            }
            
            return Response(data, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"[API ERROR] {str(e)}")
            return Response({
                "error": f"Failed to retrieve KPIs: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GetDashboardData(APIView):
    """
    Get complete dashboard data for multiple keywords
    
    Endpoint: POST /news/dashboard/
    Body: {"keywords": ["keyword1", "keyword2", ...]}
    
    Returns:
        Aggregated KPIs across all keywords
    """
    
    def post(self, request):
        try:
            keywords = request.data.get('keywords', [])
            
            if not keywords:
                return Response({
                    "error": "Keywords list is required"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Fetch all articles for these keywords
            db_articles = NewsArticle.objects.filter(keyword__in=keywords).values(
                'keyword', 'title', 'content', 'publish_date', 'url', 'authors'
            )
            
            articles = list(db_articles)
            
            if not articles:
                return Response({
                    "error": "No articles found",
                    "total_count": 0
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Calculate aggregated KPIs
            kpi_calc = KPICalculator(articles)
            kpis = kpi_calc.get_all_kpis()
            
            data = {
                "keywords": keywords,
                "total_count": len(articles),
                "dashboard_kpis": kpis
            }
            
            return Response(data, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"[API ERROR] {str(e)}")
            return Response({
                "error": f"Failed to retrieve dashboard data: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


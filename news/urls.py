from django.urls import path
from .views import SearchNews, ViewStoredNews, GetKPIs, GetDashboardData

urlpatterns = [
    # Scrape fresh news (slow, ~1 minute for 5 articles)
    path('news/scrape/<str:keyword>/', SearchNews.as_view(), name="scrape_news"),
    
    # View stored news from database (INSTANT!)
    path('news/view/<str:keyword>/', ViewStoredNews.as_view(), name="view_news"),
    
    # Get KPIs for stored articles by keyword
    path('news/kpis/<str:keyword>/', GetKPIs.as_view(), name="get_kpis"),
    
    # Get dashboard data for multiple keywords
    path('news/dashboard/', GetDashboardData.as_view(), name="dashboard"),
]




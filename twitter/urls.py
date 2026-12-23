from django.urls import path
from .views import ScrapeTwitterProfile, GetTwitterKPIs, GetCombinedDashboard

urlpatterns = [
    # Scrape Twitter profile and get KPIs
    path('twitter/<str:username>/', ScrapeTwitterProfile.as_view(), name="scrape_twitter"),
    
    # Get KPIs for stored tweets by username
    path('twitter/kpis/<str:username>/', GetTwitterKPIs.as_view(), name="get_twitter_kpis"),
    
    # Get dashboard data for multiple usernames
    path('twitter/dashboard/', GetCombinedDashboard.as_view(), name="twitter_dashboard"),
]
 
from django.urls import path
from .views import (
    dashboard_home, 
    search_results,
    GetTopContentView, 
    SearchHashtagsView, 
    GetAnalyticsKPIView,
    ComprehensiveSearchView,
    StrategicAnalyticsView,
    realtime_dashboard,
    RealTimeSearchView
)

urlpatterns = [
    # Main dashboard page
    path('', dashboard_home, name='dashboard_home'),
    path('search/', search_results, name='search_results'),
    path('realtime/', realtime_dashboard, name='realtime_dashboard'),
    
    # API endpoints
    path('api/top-content/', GetTopContentView.as_view(), name='top_content'),
    path('api/search-hashtags/', SearchHashtagsView.as_view(), name='search_hashtags'),
    path('api/analytics/', GetAnalyticsKPIView.as_view(), name='analytics_kpi'),
    path('api/search/', ComprehensiveSearchView.as_view(), name='comprehensive_search'),
    path('api/strategic-analytics/', StrategicAnalyticsView.as_view(), name='strategic_analytics'),
    
    # Real-time monitoring API
    path('api/realtime/search/', RealTimeSearchView.as_view(), name='realtime_search'),
]

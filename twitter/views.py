"""
Twitter API Views
Endpoints for scraping Twitter profiles and calculating KPIs
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .twitter_selenium_scraper import scrape_twitter_profile
from .twitter_kpi_calculator import TwitterKPICalculator
from .models import Tweet
from datetime import datetime
import json


class ScrapeTwitterProfile(APIView):
    """
    Scrape Twitter profile and return tweets with KPIs
    
    Endpoint: GET /twitter/<username>/
    
    Note: Requires Chrome running with remote debugging:
          chrome.exe --remote-debugging-port=9222 --user-data-dir="C:\\chrome-debug"
    
    Returns:
        - tweets: List of scraped tweets
        - total_count: Total number of tweets
        - kpis: All KPI metrics
    """
    
    def get(self, request, username):
        try:
            print(f"[API] Scraping Twitter profile: @{username}")
            
            # Scrape Twitter profile
            tweets = scrape_twitter_profile(username, scroll_pause=4)
            
            if not tweets:
                return Response({
                    "error": f"No tweets found for @{username}",
                    "note": "Make sure Chrome is running with: chrome.exe --remote-debugging-port=9222",
                    "total_count": 0
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Calculate KPIs
            kpi_calc = TwitterKPICalculator(tweets)
            kpis = kpi_calc.get_all_kpis()
            
            # Store in database
            self._save_to_database(tweets, username)
            
            # Prepare response
            data = {
                "username": username,
                "scraped_at": datetime.now().isoformat(),
                "tweets": tweets[:50],  # Return first 50 for display
                "total_count": len(tweets),
                "kpis": kpis
            }
            
            print(f"[API] Successfully scraped {len(tweets)} tweets from @{username}")
            return Response(data, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"[API ERROR] {str(e)}")
            return Response({
                "error": f"Failed to scrape Twitter: {str(e)}",
                "troubleshooting": [
                    "Make sure Chrome is running with remote debugging",
                    "Command: chrome.exe --remote-debugging-port=9222 --user-data-dir=\"C:\\chrome-debug\"",
                    "Make sure you can access https://x.com in that Chrome window"
                ]
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _save_to_database(self, tweets, username):
        """Save tweets to database"""
        try:
            for tweet in tweets:
                Tweet.objects.update_or_create(
                    tweet_id=tweet['tweet_id'],
                    defaults={
                        'username': username,
                        'text': tweet.get('text', ''),
                        'created_at': tweet.get('created_at'),
                        'retweet_count': tweet.get('retweet_count', 0),
                        'favorite_count': tweet.get('favorite_count', 0),
                        'reply_count': tweet.get('reply_count', 0),
                        'quote_count': tweet.get('quote_count', 0),
                        'url': tweet.get('url', ''),
                        'scraped_at': datetime.now()
                    }
                )
        except Exception as e:
            print(f"[DB ERROR] {str(e)}")


class GetTwitterKPIs(APIView):
    """
    Get KPIs for a specific Twitter username from database
    
    Endpoint: GET /twitter/kpis/<username>/
    
    Returns:
        All KPI metrics for stored tweets
    """
    
    def get(self, request, username):
        try:
            # Fetch tweets from database
            db_tweets = Tweet.objects.filter(username=username).values(
                'tweet_id', 'text', 'created_at', 'retweet_count', 
                'favorite_count', 'reply_count', 'quote_count', 'url'
            )
            
            tweets = list(db_tweets)
            
            if not tweets:
                return Response({
                    "error": f"No tweets found for @{username}",
                    "total_count": 0
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Calculate KPIs
            kpi_calc = TwitterKPICalculator(tweets)
            kpis = kpi_calc.get_all_kpis()
            
            data = {
                "username": username,
                "total_count": len(tweets),
                "kpis": kpis
            }
            
            return Response(data, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"[API ERROR] {str(e)}")
            return Response({
                "error": f"Failed to retrieve KPIs: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GetCombinedDashboard(APIView):
    """
    Get combined dashboard data from multiple Twitter accounts
    
    Endpoint: POST /twitter/dashboard/
    Body: {"usernames": ["username1", "username2", ...]}
    
    Returns:
        Aggregated KPIs across all usernames
    """
    
    def post(self, request):
        try:
            usernames = request.data.get('usernames', [])
            
            if not usernames:
                return Response({
                    "error": "Usernames list is required"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Fetch all tweets for these usernames
            db_tweets = Tweet.objects.filter(username__in=usernames).values(
                'username', 'tweet_id', 'text', 'created_at', 'retweet_count',
                'favorite_count', 'reply_count', 'quote_count', 'url'
            )
            
            tweets = list(db_tweets)
            
            if not tweets:
                return Response({
                    "error": "No tweets found",
                    "total_count": 0
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Calculate aggregated KPIs
            kpi_calc = TwitterKPICalculator(tweets)
            kpis = kpi_calc.get_all_kpis()
            
            data = {
                "usernames": usernames,
                "total_count": len(tweets),
                "dashboard_kpis": kpis
            }
            
            return Response(data, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"[API ERROR] {str(e)}")
            return Response({
                "error": f"Failed to retrieve dashboard data: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

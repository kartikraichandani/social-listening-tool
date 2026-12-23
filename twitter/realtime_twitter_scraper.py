"""
Real-time Twitter Scraper using twitterapi.io
Fetches tweets based on keywords for Chhattisgarh context
"""

import requests
import time
import os
from datetime import datetime
from django.utils import timezone
from .models import Tweet


class RealTimeTwitterScraper:
    """
    Fetches real-time tweets using twitterapi.io API
    """
    
    def __init__(self, api_key=None):
        # Get API key from environment variable or use provided key
        self.api_key = api_key or os.getenv('TWITTER_API_KEY')
        self.base_url = "https://api.twitterapi.io/twitter/tweet/advanced_search"
        self.headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }
    
    def search_keyword_chhattisgarh(self, keyword, max_results=5):
        """
        Search tweets for keyword + Chhattisgarh context
        
        Args:
            keyword (str): Search keyword (e.g., "poverty", "health")
            max_results (int): Number of tweets to fetch (default: 5)
        
        Returns:
            list: List of tweet dictionaries in Django model format
        """
        # Combine keyword with Chhattisgarh for regional focus
        query = f"{keyword} Chhattisgarh"
        
        params = {
            "query": query,
            "max_results": max_results
        }
        
        try:
            print(f"🔍 Searching Twitter for: {query}")
            
            response = requests.get(
                self.base_url,
                headers=self.headers,
                params=params,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                tweets = data.get('tweets', [])
                
                print(f"✅ Found {len(tweets)} tweets")
                
                # Transform to Django model format
                transformed_tweets = []
                for tweet_data in tweets:
                    transformed = self._transform_tweet(tweet_data, keyword)
                    transformed_tweets.append(transformed)
                
                return transformed_tweets
            
            elif response.status_code == 429:
                print("⚠️ Rate limit hit - wait 5 seconds")
                return []
            
            else:
                print(f"❌ Error {response.status_code}: {response.text}")
                return []
        
        except Exception as e:
            print(f"❌ Request Error: {str(e)}")
            return []
    
    def _transform_tweet(self, api_tweet, search_keyword):
        """
        Transform twitterapi.io tweet to Django model format
        
        Args:
            api_tweet (dict): Raw tweet from API
            search_keyword (str): The keyword used for searching
        
        Returns:
            dict: Tweet in Django model format
        """
        author = api_tweet.get("author", {})
        
        tweet_id = str(api_tweet.get("id", ""))
        # API uses camelCase: userName not username
        username = author.get("userName", "unknown")
        text = api_tweet.get("text", "")
        
        return {
            "tweet_id": tweet_id,
            "username": username,
            "text": text,
            # API uses camelCase: createdAt not created_at
            "created_at": api_tweet.get("createdAt", ""),
            # API uses camelCase: retweetCount not retweet_count
            "retweet_count": api_tweet.get("retweetCount", 0),
            # API uses camelCase: likeCount not like_count
            "favorite_count": api_tweet.get("likeCount", 0),
            # API uses camelCase: replyCount not reply_count
            "reply_count": api_tweet.get("replyCount", 0),
            # API uses camelCase: quoteCount not quote_count
            "quote_count": api_tweet.get("quoteCount", 0),
            "url": f"https://x.com/{username}/status/{tweet_id}",
            "scraped_at": timezone.now(),  # Use timezone-aware datetime
            "search_keyword": search_keyword  # Track which keyword found this
        }
    
    def save_to_database(self, tweets_data):
        """
        Save tweets to Django database
        
        Args:
            tweets_data (list): List of tweet dictionaries
        
        Returns:
            dict: Statistics about saved tweets
        """
        saved_count = 0
        duplicate_count = 0
        
        for tweet_data in tweets_data:
            tweet_id = tweet_data.get('tweet_id')
            
            # Check if already exists
            if Tweet.objects.filter(tweet_id=tweet_id).exists():
                duplicate_count += 1
                continue
            
            # Create new tweet
            try:
                Tweet.objects.create(
                    username=tweet_data.get('username'),
                    tweet_id=tweet_id,
                    text=tweet_data.get('text'),
                    created_at=tweet_data.get('created_at'),
                    retweet_count=tweet_data.get('retweet_count', 0),
                    favorite_count=tweet_data.get('favorite_count', 0),
                    reply_count=tweet_data.get('reply_count', 0),
                    quote_count=tweet_data.get('quote_count', 0),
                    url=tweet_data.get('url')
                )
                saved_count += 1
            except Exception as e:
                print(f"Error saving tweet {tweet_id}: {str(e)}")
        
        return {
            'saved': saved_count,
            'duplicates': duplicate_count,
            'total': len(tweets_data)
        }
    
    def fetch_and_save(self, keyword, max_results=5):
        """
        Complete workflow: Fetch tweets and save to database
        
        Args:
            keyword (str): Search keyword
            max_results (int): Number of tweets to fetch
        
        Returns:
            dict: Results with tweets and save statistics
        """
        # Fetch tweets
        tweets = self.search_keyword_chhattisgarh(keyword, max_results)
        
        if not tweets:
            return {
                'success': False,
                'tweets': [],
                'stats': {'saved': 0, 'duplicates': 0, 'total': 0}
            }
        
        # Save to database
        stats = self.save_to_database(tweets)
        
        return {
            'success': True,
            'tweets': tweets,
            'stats': stats,
            'keyword': keyword
        }


# Convenience function for quick use
def fetch_realtime_tweets(keyword, max_results=5):
    """
    Quick function to fetch and save real-time tweets
    
    Args:
        keyword (str): Search keyword
        max_results (int): Number of tweets to fetch
    
    Returns:
        dict: Results with tweets and statistics
    """
    scraper = RealTimeTwitterScraper()
    return scraper.fetch_and_save(keyword, max_results)

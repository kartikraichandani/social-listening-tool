"""
Comprehensive Search Engine
Searches across database, Google News, and Twitter with keyword expansion
"""

from django.db.models import Q
from twitter.models import Tweet
from news.models import NewsArticle
from news.google_news_selenium_scraper import GoogleNewsSeleniumScraper
from twitter.twitter_selenium_scraper import TwitterSeleniumScraper
from newspaper import Article
import re
from datetime import datetime, timedelta


class SearchEngine:
    """
    Unified search engine for tweets, news, and live scraping
    """
    
    # Keyword expansion dictionary - add related terms
    RELATED_KEYWORDS = {
        'poverty': ['poor', 'economic hardship', 'low income', 'unemployment', 'financial crisis', 'destitute'],
        'farmers': ['agriculture', 'farming', 'kisan', 'crop', 'agricultural', 'peasant', 'cultivation'],
        'education': ['school', 'college', 'student', 'teacher', 'literacy', 'learning', 'academic'],
        'health': ['medical', 'hospital', 'disease', 'healthcare', 'doctor', 'patient', 'clinic'],
        'infrastructure': ['roads', 'bridges', 'construction', 'development', 'building', 'transport'],
        'employment': ['job', 'work', 'unemployment', 'career', 'occupation', 'livelihood'],
        'corruption': ['scam', 'fraud', 'bribery', 'embezzlement', 'misappropriation', 'dishonest'],
        'politics': ['election', 'government', 'minister', 'politician', 'party', 'political', 'BJP', 'Congress'],
        'environment': ['pollution', 'climate', 'forest', 'nature', 'ecology', 'green', 'conservation'],
        'women': ['girl', 'female', 'lady', 'woman', 'gender', 'mahila'],
        'child': ['children', 'kid', 'young', 'juvenile', 'minor', 'adolescent'],
        'tribal': ['adivasi', 'indigenous', 'tribe', 'scheduled tribe', 'ST'],
        'raipur': ['capital', 'city center', 'naya raipur'],
        'bastar': ['dantewada', 'jagdalpur', 'kanker', 'sukma'],
    }
    
    def __init__(self):
        self.results = {
            'tweets': [],
            'news': [],
            'live_tweets': [],
            'live_news': []
        }
        
    def expand_keywords(self, keyword):
        """
        Expand a keyword to include related terms
        
        Args:
            keyword (str): The search keyword
            
        Returns:
            list: List of keywords including the original and related terms
        """
        keyword_lower = keyword.lower()
        expanded = [keyword]
        
        # Check if keyword is in our dictionary
        for key, related in self.RELATED_KEYWORDS.items():
            if key in keyword_lower or keyword_lower in key:
                expanded.extend(related)
                
        # Check if keyword appears in any related terms
        for key, related in self.RELATED_KEYWORDS.items():
            for term in related:
                if keyword_lower in term.lower() or term.lower() in keyword_lower:
                    expanded.append(key)
                    expanded.extend(related)
                    break
                    
        # Remove duplicates and return
        return list(set(expanded))
    
    def search_database_tweets(self, keywords):
        """
        Search tweets in database
        
        Args:
            keywords (list): List of keywords to search
            
        Returns:
            QuerySet: Filtered tweets
        """
        query = Q()
        
        for keyword in keywords:
            query |= Q(text__icontains=keyword) | Q(username__icontains=keyword)
        
        tweets = Tweet.objects.filter(query).order_by('-scraped_at')[:100]
        
        return tweets
    
    def search_database_news(self, keywords):
        """
        Search news articles in database
        
        Args:
            keywords (list): List of keywords to search
            
        Returns:
            QuerySet: Filtered news articles
        """
        query = Q()
        
        for keyword in keywords:
            query |= (
                Q(title__icontains=keyword) | 
                Q(content__icontains=keyword) | 
                Q(keyword__icontains=keyword)
            )
        
        articles = NewsArticle.objects.filter(query).order_by('-scraped_at')[:100]
        
        return articles
    
    def search_live_twitter(self, keyword, max_tweets=20):
        """
        Search Twitter live (if handle or specific search)
        
        Args:
            keyword (str): Search keyword or Twitter handle
            max_tweets (int): Maximum tweets to fetch
            
        Returns:
            list: List of tweet dictionaries
        """
        try:
            # Check if it's a Twitter handle
            if keyword.startswith('@'):
                username = keyword[1:]  # Remove @
            elif re.match(r'^[A-Za-z0-9_]{1,15}$', keyword):
                # Could be a username (no spaces, valid characters)
                username = keyword
            else:
                # Not a valid Twitter handle, skip live search
                return []
            
            print(f"[LIVE TWITTER] Searching for @{username}")
            
            scraper = TwitterSeleniumScraper(headless=True)
            tweets = scraper.scrape_profile(username, scroll_pause=2, max_same_height=2)
            scraper.close()
            
            # Limit results
            return tweets[:max_tweets] if tweets else []
            
        except Exception as e:
            print(f"[ERROR] Live Twitter search failed: {e}")
            return []
    
    def search_live_google_news(self, keywords, max_articles=20):
        """
        Search Google News live
        
        Args:
            keywords (list): List of search keywords
            max_articles (int): Maximum articles to fetch
            
        Returns:
            list: List of article dictionaries
        """
        try:
            print(f"[LIVE NEWS] Searching Google News for: {keywords}")
            
            scraper = GoogleNewsSeleniumScraper(headless=True)
            scraper._setup_driver()
            
            all_articles = []
            
            # Search for main keyword and top 2 related terms
            search_terms = keywords[:3]  # Limit to avoid too many requests
            
            for term in search_terms:
                articles = scraper.scrape_query(
                    query=f"{term} Chhattisgarh",
                    max_scrolls=3,
                    max_articles=10
                )
                all_articles.extend(articles)
                
                if len(all_articles) >= max_articles:
                    break
            
            scraper.driver.quit()
            
            # Remove duplicates by URL
            seen_urls = set()
            unique_articles = []
            for article in all_articles:
                if article.get('url') not in seen_urls:
                    seen_urls.add(article['url'])
                    unique_articles.append(article)
            
            return unique_articles[:max_articles]
            
        except Exception as e:
            print(f"[ERROR] Live Google News search failed: {e}")
            return []
    
    def search(self, keyword, search_live=False, max_live_results=15):
        """
        Comprehensive search across all sources
        
        Args:
            keyword (str): Search keyword
            search_live (bool): Whether to perform live scraping
            max_live_results (int): Max results from live sources
            
        Returns:
            dict: Search results from all sources
        """
        print(f"\n[SEARCH ENGINE] Searching for: {keyword}")
        print(f"[SEARCH ENGINE] Live search: {search_live}")
        
        # Expand keywords
        expanded_keywords = self.expand_keywords(keyword)
        print(f"[SEARCH ENGINE] Expanded keywords: {expanded_keywords[:5]}...")
        
        # Search database
        db_tweets = self.search_database_tweets(expanded_keywords)
        db_news = self.search_database_news(expanded_keywords)
        
        print(f"[DATABASE] Found {db_tweets.count()} tweets, {db_news.count()} news articles")
        
        # Convert to dictionaries
        self.results['tweets'] = [
            {
                'id': tweet.id,
                'username': tweet.username,
                'text': tweet.text,
                'created_at': tweet.created_at,
                'retweet_count': tweet.retweet_count,
                'favorite_count': tweet.favorite_count,
                'reply_count': tweet.reply_count,
                'engagement': tweet.retweet_count + tweet.favorite_count + tweet.reply_count,
                'url': tweet.url,
                'source': 'database'
            }
            for tweet in db_tweets
        ]
        
        self.results['news'] = [
            {
                'id': article.id,
                'keyword': article.keyword,
                'title': article.title,
                'content': article.content[:300] + '...' if len(article.content) > 300 else article.content,
                'url': article.url,
                'publish_date': article.publish_date.isoformat() if article.publish_date else None,
                'scraped_at': article.scraped_at.isoformat(),
                'source': 'database'
            }
            for article in db_news
        ]
        
        # Live search if requested
        if search_live:
            # Search Twitter live (only if it looks like a handle)
            live_tweets = self.search_live_twitter(keyword, max_tweets=max_live_results)
            self.results['live_tweets'] = [
                {**tweet, 'source': 'live_twitter'}
                for tweet in live_tweets
            ]
            
            # Search Google News live
            live_news = self.search_live_google_news(expanded_keywords, max_articles=max_live_results)
            self.results['live_news'] = [
                {**article, 'source': 'live_google'}
                for article in live_news
            ]
            
            print(f"[LIVE] Found {len(live_tweets)} live tweets, {len(live_news)} live news")
        
        # Calculate totals
        total_results = {
            'query': keyword,
            'expanded_keywords': expanded_keywords[:10],  # Return first 10 for display
            'total_tweets': len(self.results['tweets']) + len(self.results['live_tweets']),
            'total_news': len(self.results['news']) + len(self.results['live_news']),
            'database_tweets': len(self.results['tweets']),
            'database_news': len(self.results['news']),
            'live_tweets': len(self.results['live_tweets']),
            'live_news': len(self.results['live_news']),
            'tweets': self.results['tweets'] + self.results['live_tweets'],
            'news': self.results['news'] + self.results['live_news']
        }
        
        print(f"[RESULTS] Total: {total_results['total_tweets']} tweets, {total_results['total_news']} news")
        
        return total_results


def quick_search(keyword, search_live=False):
    """
    Quick search function for easy use
    
    Args:
        keyword (str): Search keyword
        search_live (bool): Whether to search live sources
        
    Returns:
        dict: Search results
    """
    engine = SearchEngine()
    return engine.search(keyword, search_live=search_live)

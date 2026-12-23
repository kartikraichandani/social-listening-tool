from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.cache import never_cache, cache_page
from django.utils.decorators import method_decorator
from django.core.cache import cache
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Q, Sum, Avg, Count
from news.models import NewsArticle
from twitter.models import Tweet
from .news_ranker import rank_news_articles
from .tweet_filter import filter_chhattisgarh_tweets
from . import analytics_helpers as ah
from .search_engine import SearchEngine
import logging
from datetime import datetime, timedelta, timezone
from collections import defaultdict, Counter
import re

logger = logging.getLogger(__name__)


def _parse_tweet_date(raw_date):
    """Parse Twitter's 'Wed Oct 15 12:05:59 +0000 2025' format; unparseable/empty sorts oldest."""
    if not raw_date:
        return datetime.min.replace(tzinfo=timezone.utc)
    try:
        return datetime.strptime(raw_date, '%a %b %d %H:%M:%S %z %Y')
    except ValueError:
        try:
            parsed = datetime.fromisoformat(raw_date.replace('Z', '+00:00'))
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            return datetime.min.replace(tzinfo=timezone.utc)


@never_cache
def dashboard_home(request):
    """Render the main dashboard HTML page"""
    response = render(request, 'dashboard/index.html')
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response


@never_cache
def search_results(request):
    """Render the search results page"""
    keyword = request.GET.get('keyword', '')
    response = render(request, 'dashboard/search_results.html', {'keyword': keyword})
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response


class GetTopContentView(APIView):
    """
    Get top tweets and news for Chhattisgarh
    
    GET /dashboard/top-content/?keyword=optional
    
    Returns:
        Top 1000 tweets (by engagement) and top 50 news articles
    """
    
    def get(self, request):
        try:
            keyword = request.query_params.get('keyword', '')
            
            # Get tweets and filter for Chhattisgarh-only
            if keyword:
                tweets = Tweet.objects.filter(
                    Q(username__icontains=keyword) | 
                    Q(text__icontains=keyword)
                )
            else:
                tweets = Tweet.objects.all()
            
            # Filter for Chhattisgarh-related tweets only
            chhattisgarh_tweets = filter_chhattisgarh_tweets(tweets)
            
            # Sort by recency (most recent first), most engaging as tiebreaker
            sorted_tweets = sorted(
                chhattisgarh_tweets,
                key=lambda t: (
                    _parse_tweet_date(t.created_at),
                    t.retweet_count +
                    t.favorite_count +
                    getattr(t, 'reply_count', 0) +
                    getattr(t, 'quote_count', 0)
                ),
                reverse=True
            )[:1000]
            
            tweets_data = [{
                'username': tweet.username,
                'author': tweet.username,
                'text': tweet.text,
                'engagement': (
                    tweet.retweet_count + 
                    tweet.favorite_count + 
                    getattr(tweet, 'reply_count', 0) + 
                    getattr(tweet, 'quote_count', 0)
                ),
                'retweet_count': tweet.retweet_count,
                'favorite_count': tweet.favorite_count,
                'likes': tweet.favorite_count,
                'reply_count': getattr(tweet, 'reply_count', 0),
                'quote_count': getattr(tweet, 'quote_count', 0),
                'url': tweet.url,
                'created_at': tweet.created_at.isoformat() if tweet.created_at and hasattr(tweet.created_at, 'isoformat') else str(tweet.created_at) if tweet.created_at else None,
                'date': tweet.created_at.isoformat() if tweet.created_at and hasattr(tweet.created_at, 'isoformat') else str(tweet.created_at) if tweet.created_at else None
            } for tweet in sorted_tweets]
            
            # Get and rank news articles by reach score
            if keyword:
                news = NewsArticle.objects.filter(
                    Q(keyword__icontains=keyword) |
                    Q(title__icontains=keyword) |
                    Q(content__icontains=keyword)
                )[:50]  # Get more articles for ranking
            else:
                news = NewsArticle.objects.all()[:50]  # Get more articles for ranking
            
            # Rank articles by reach score (sentiment, relevance, depth, recency)
            ranked_news = rank_news_articles(news, keyword=keyword, limit=50)
            
            news_data = [{
                'title': item['article'].title,
                'content': item['article'].content[:200] + '...' if len(item['article'].content) > 200 else item['article'].content,
                'description': item['article'].content[:200] + '...' if len(item['article'].content) > 200 else item['article'].content,
                'url': item['article'].url,
                'keyword': item['article'].keyword,
                'source': getattr(item['article'], 'source', None) or item['article'].keyword or 'News',
                'publish_date': item['article'].publish_date.isoformat() if item['article'].publish_date else None,
                'date': item['article'].publish_date.isoformat() if item['article'].publish_date else (item['article'].scraped_at.isoformat() if item['article'].scraped_at else None),
                'scraped_at': item['article'].scraped_at.isoformat() if item['article'].scraped_at else None,
                'reach_score': item['total_score'],
                'sentiment': 'Positive' if item['sentiment_score'] and item['sentiment_score'] > 0 else 'Negative' if item['sentiment_score'] and item['sentiment_score'] < 0 else None,
                'scores': {
                    'sentiment': item['sentiment_score'],
                    'relevance': item['relevance_score'],
                    'depth': item['depth_score'],
                    'recency': item['recency_score']
                }
            } for item in ranked_news]
            
            return Response({
                'tweets': tweets_data,
                'news': news_data,
                'keyword': keyword if keyword else 'all',
                'tweet_count': len(tweets_data),
                'news_count': len(news_data)
            })
        
        except Exception as e:
            logger.error(f"Error fetching top content: {e}", exc_info=True)
            return Response({
                'error': 'Failed to fetch content',
                'details': str(e)
            }, status=500)


class SearchHashtagsView(APIView):
    """
    Search for available hashtags/keywords in database
    
    GET /dashboard/search-hashtags/?q=farmer
    
    Returns:
        List of available keywords with counts
    """
    
    def get(self, request):
        try:
            query = request.query_params.get('q', '')
            
            # Get unique keywords from news
            news_keywords = NewsArticle.objects.values('keyword').distinct()
            
            # Get unique usernames from tweets (treated as hashtags)
            tweet_usernames = Tweet.objects.values('username').distinct()
            
            results = []
            
            # Process news keywords
            for nk in news_keywords:
                keyword = nk['keyword']
                if not query or query.lower() in keyword.lower():
                    count = NewsArticle.objects.filter(keyword=keyword).count()
                    results.append({
                        'hashtag': keyword,
                        'type': 'news',
                        'count': count
                    })
            
            # Process tweet usernames
            for tu in tweet_usernames:
                username = tu['username']
                if not query or query.lower() in username.lower():
                    count = Tweet.objects.filter(username=username).count()
                    results.append({
                        'hashtag': username,
                        'type': 'twitter',
                        'count': count
                    })
            
            # Sort by count descending
            results.sort(key=lambda x: x['count'], reverse=True)
            
            return Response({
                'results': results,
                'total': len(results)
            })
        
        except Exception as e:
            logger.error(f"Error searching hashtags: {e}", exc_info=True)
            return Response({
                'error': 'Search failed',
                'details': str(e)
            }, status=500)

class GetAnalyticsKPIView(APIView):
    """
    Get comprehensive KPI analytics for dashboard
    
    GET /dashboard/api/analytics/
    
    Returns:
        - 8 Twitter Analytics
        - 8 News Analytics
        - 3 Common Analytics
    """
    
    def get(self, request):
        try:
            # Get all Chhattisgarh tweets and news
            all_tweets = Tweet.objects.all()
            chhattisgarh_tweets = filter_chhattisgarh_tweets(all_tweets)
            all_news = NewsArticle.objects.all()
            
            # Twitter Analytics (8)
            twitter_analytics = {
                'word_cloud': ah.twitter_word_cloud(chhattisgarh_tweets),
                'sentiment_distribution': ah.twitter_sentiment(chhattisgarh_tweets),
                'hashtag_trends': ah.twitter_hashtags(chhattisgarh_tweets),
                'viral_scores': ah.twitter_viral_scores(chhattisgarh_tweets),
                'reply_rates': ah.twitter_reply_rates(chhattisgarh_tweets),
                'account_types': ah.twitter_account_types(chhattisgarh_tweets),
                'tweet_length': ah.twitter_length_analysis(chhattisgarh_tweets),
                'hourly_engagement': ah.twitter_hourly_engagement(chhattisgarh_tweets)
            }
            
            # News Analytics (8)
            news_analytics = {
                'word_cloud': ah.news_word_cloud(all_news),
                'sentiment_distribution': ah.news_sentiment(all_news),
                'top_topics': ah.news_topics(all_news),
                'source_quality': ah.news_source_quality(all_news),
                'reach_distribution': ah.news_reach_distribution(all_news, rank_news_articles),
                'content_depth': ah.news_content_depth(all_news),
                'publication_timing': ah.news_publication_timing(all_news),
                'geographic_coverage': ah.news_geographic_coverage(all_news)
            }
            
            # Common Analytics (3)
            common_analytics = {
                'overall_sentiment': ah.common_sentiment_trends(chhattisgarh_tweets, all_news),
                'content_volume': ah.common_content_volume(chhattisgarh_tweets, all_news),
                'cross_platform_topics': ah.common_cross_platform_topics(chhattisgarh_tweets, all_news)
            }
            
            return Response({
                'twitter': twitter_analytics,
                'news': news_analytics,
                'common': common_analytics
            })
        
        except Exception as e:
            logger.error(f"Error calculating analytics KPIs: {e}", exc_info=True)
            return Response({
                'error': 'Failed to calculate analytics',
                'details': str(e)
            }, status=500)
    
    def _calculate_engagement_trends(self, tweets):
        """Calculate engagement trends over last 7 days"""
        trends = defaultdict(int)
        
        for tweet in tweets:
            if tweet.created_at:
                try:
                    if hasattr(tweet.created_at, 'date'):
                        date_str = tweet.created_at.date().isoformat()
                    else:
                        # Parse string date
                        date_str = str(tweet.created_at).split()[0]
                    
                    engagement = (
                        tweet.retweet_count + tweet.favorite_count + 
                        getattr(tweet, 'reply_count', 0) + 
                        getattr(tweet, 'quote_count', 0)
                    )
                    trends[date_str] += engagement
                except:
                    pass
        
        # Sort by date and return
        sorted_trends = sorted(trends.items())
        return {
            'labels': [item[0] for item in sorted_trends],
            'data': [item[1] for item in sorted_trends]
        }
    
    def _calculate_top_accounts(self, tweets):
        """Get top 5 accounts by total engagement"""
        account_engagement = defaultdict(int)
        
        for tweet in tweets:
            engagement = (
                tweet.retweet_count + tweet.favorite_count + 
                getattr(tweet, 'reply_count', 0) + 
                getattr(tweet, 'quote_count', 0)
            )
            account_engagement[tweet.username] += engagement
        
        # Sort and get top 5
        sorted_accounts = sorted(
            account_engagement.items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:5]
        
        return {
            'labels': [f"@{account[0]}" for account in sorted_accounts],
            'data': [account[1] for account in sorted_accounts]
        }
    
    def _calculate_growth_metrics(self, tweets, news):
        """Calculate growth comparing recent vs previous period"""
        now = datetime.now()
        
        # Recent tweets (last 3 days if we have dates)
        recent_count = 0
        previous_count = 0
        
        for tweet in tweets:
            if tweet.created_at:
                try:
                    if hasattr(tweet.created_at, 'date'):
                        days_ago = (now.date() - tweet.created_at.date()).days
                    else:
                        # Can't calculate, just count all
                        recent_count += 1
                        continue
                    
                    if days_ago <= 3:
                        recent_count += 1
                    elif days_ago <= 6:
                        previous_count += 1
                except:
                    recent_count += 1
        
        # Calculate percentage change
        if previous_count > 0:
            tweet_growth = ((recent_count - previous_count) / previous_count) * 100
        else:
            tweet_growth = 100 if recent_count > 0 else 0
        
        # News growth (simplified)
        total_news = news.count()
        news_growth = 15  # Placeholder as we don't have historical data
        
        return {
            'tweet_growth': round(tweet_growth, 1),
            'news_growth': round(news_growth, 1),
            'engagement_growth': round((tweet_growth + news_growth) / 2, 1)
        }
    
    def _calculate_peak_times(self, tweets):
        """Calculate peak posting times (hour distribution)"""
        hour_distribution = defaultdict(int)
        
        for tweet in tweets:
            if tweet.created_at:
                try:
                    if hasattr(tweet.created_at, 'hour'):
                        hour = tweet.created_at.hour
                    else:
                        # Try to parse time from string
                        time_str = str(tweet.created_at)
                        if ' ' in time_str:
                            hour = int(time_str.split()[1].split(':')[0])
                        else:
                            continue
                    
                    hour_distribution[hour] += 1
                except:
                    pass
        
        # Return top 6 hours
        sorted_hours = sorted(
            hour_distribution.items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:6]
        
        return {
            'labels': [f"{hour:02d}:00" for hour, _ in sorted_hours],
            'data': [count for _, count in sorted_hours]
        }


class ComprehensiveSearchView(APIView):
    """
    Comprehensive search across database, Google News, and Twitter
    
    GET /dashboard/api/search/?q=poverty&live=true
    
    Query Parameters:
        q (str): Search query (required)
        live (bool): Whether to search live sources (default: false)
        max_results (int): Max results per source (default: 20)
    
    Returns:
        - Database tweets and news
        - Live tweets (if Twitter handle detected)
        - Live Google News articles
        - Expanded keywords
        - Total counts
    """
    
    def get(self, request):
        try:
            query = request.query_params.get('q', '').strip()
            search_live = request.query_params.get('live', 'false').lower() == 'true'
            max_results = int(request.query_params.get('max_results', 20))
            
            if not query:
                return Response({
                    'error': 'Query parameter "q" is required',
                    'example': '/dashboard/api/search/?q=poverty&live=true'
                }, status=400)
            
            logger.info(f"Search request: query={query}, live={search_live}")
            
            # Use search engine
            engine = SearchEngine()
            results = engine.search(
                keyword=query,
                search_live=search_live,
                max_live_results=max_results
            )
            
            return Response(results)
        
        except Exception as e:
            logger.error(f"Search error: {e}", exc_info=True)
            return Response({
                'error': 'Search failed',
                'details': str(e)
            }, status=500)


@method_decorator(cache_page(60 * 5), name='dispatch')
class StrategicAnalyticsView(APIView):
    """
    Strategic Analytics KPIs - Macro-level governance insights combining News + Twitter
    
    GET /dashboard/api/strategic-analytics/
    
    Returns:
        snapshot: Big numbers (KPI 1-3)
        reasoning: Trends & comparison (KPI 4-5)
        mitigation: Strategy & context (KPI 6)
        additional: Extended insights (KPI 7-11)
    """
    
    def get(self, request):
        try:
            # Get all data
            all_tweets = Tweet.objects.all()
            chhattisgarh_tweets = filter_chhattisgarh_tweets(all_tweets)
            all_news = NewsArticle.objects.all()
            
            # Calculate all strategic KPIs
            snapshot = self._calculate_snapshot(chhattisgarh_tweets, all_news)
            reasoning = self._calculate_reasoning(chhattisgarh_tweets, all_news)
            mitigation = self._calculate_mitigation(chhattisgarh_tweets, all_news)
            additional = self._calculate_additional(chhattisgarh_tweets, all_news)
            
            return Response({
                'snapshot': snapshot,
                'reasoning': reasoning,
                'mitigation': mitigation,
                'additional': additional,
                'timestamp': datetime.now().isoformat()
            })
        
        except Exception as e:
            logger.error(f"Strategic analytics error: {e}", exc_info=True)
            return Response({
                'error': 'Failed to calculate strategic analytics',
                'details': str(e)
            }, status=500)
    
    def _analyze_sentiment(self, text):
        """
        Analyze sentiment of text using keyword-based classification
        Returns: 'Positive', 'Negative', or 'Neutral'
        """
        text_lower = text.lower()
        
        positive_words = [
            'good', 'great', 'success', 'achievement', 'excellent', 'improve', 
            'benefit', 'progress', 'development', 'growth', 'sफल', 'अच्छा', 'विकास'
        ]
        negative_words = [
            'bad', 'poor', 'crisis', 'problem', 'issue', 'complaint', 'protest',
            'delay', 'failure', 'corruption', 'scam', 'समस्या', 'खराब', 'विरोध', 'भ्रष्टाचार'
        ]
        
        # Count occurrences with weighted scoring
        pos_count = sum(2 if word in text_lower else 0 for word in positive_words[:5]) + \
                   sum(1 if word in text_lower else 0 for word in positive_words[5:])
        neg_count = sum(2 if word in text_lower else 0 for word in negative_words[:7]) + \
                   sum(1 if word in text_lower else 0 for word in negative_words[7:])
        
        # Classify based on weighted scores
        if neg_count > pos_count + 1:  # Threshold for negative
            return 'Negative'
        elif pos_count > neg_count + 1:  # Threshold for positive
            return 'Positive'
        else:
            return 'Neutral'
    
    def _calculate_snapshot(self, tweets, news):
        """KPI 1-3: The Snapshot (Big Numbers)"""
        
        # KPI 1: Aggregated Sentiment Score (FIXED - Platform Balanced)
        tweet_sentiment = ah.twitter_sentiment(tweets)
        news_sentiment = ah.news_sentiment(news)
        
        # Calculate Twitter sentiment score (0-100)
        tweet_pos = tweet_sentiment['data'][0]
        tweet_neu = tweet_sentiment['data'][1]
        tweet_neg = tweet_sentiment['data'][2]
        tweet_total = tweet_pos + tweet_neu + tweet_neg
        
        if tweet_total > 0:
            twitter_score = int((tweet_pos * 100 + tweet_neu * 50) / tweet_total)
        else:
            twitter_score = 50
        
        # Calculate News sentiment score (0-100)
        news_pos = news_sentiment['data'][0]
        news_neu = news_sentiment['data'][1]
        news_neg = news_sentiment['data'][2]
        news_total = news_pos + news_neu + news_neg
        
        if news_total > 0:
            news_score = int((news_pos * 100 + news_neu * 50) / news_total)
        else:
            news_score = 50
        
        # Aggregate with equal weighting (prevents volume bias)
        sentiment_score = int((twitter_score + news_score) / 2)
        
        # Mock "yesterday" comparison (would need historical data)
        change_vs_yesterday = 2  # Placeholder
        trend = 'rising' if change_vs_yesterday > 0 else 'falling' if change_vs_yesterday < 0 else 'stable'
        
        # KPI 2: Active "Tribe" Conversations
        # Categorize based on keywords
        tribal_keywords = ['tribal', 'tribe', 'adivasi', 'bastar', 'आदिवासी', 'जनजाति']
        urban_keywords = ['city', 'urban', 'metro', 'raipur', 'bilaspur', 'शहर']
        farmer_keywords = ['farmer', 'agriculture', 'crop', 'paddy', 'किसान', 'खेती']
        education_keywords = ['education', 'school', 'student', 'शिक्षा', 'छात्र']
        women_keywords = ['women', 'girl', 'mahila', 'beti', 'महिला', 'लड़की']
        
        segments = {
            'Tribal': 0,
            'Urban': 0,
            'Farmer': 0,
            'Education': 0,
            'Women': 0
        }
        
        for tweet in tweets:
            text_lower = tweet.text.lower()
            if any(kw in text_lower for kw in tribal_keywords):
                segments['Tribal'] += 1
            if any(kw in text_lower for kw in urban_keywords):
                segments['Urban'] += 1
            if any(kw in text_lower for kw in farmer_keywords):
                segments['Farmer'] += 1
            if any(kw in text_lower for kw in education_keywords):
                segments['Education'] += 1
            if any(kw in text_lower for kw in women_keywords):
                segments['Women'] += 1
        
        for article in news:
            text_lower = (article.title + ' ' + article.content[:500]).lower()
            if any(kw in text_lower for kw in tribal_keywords):
                segments['Tribal'] += 1
            if any(kw in text_lower for kw in urban_keywords):
                segments['Urban'] += 1
            if any(kw in text_lower for kw in farmer_keywords):
                segments['Farmer'] += 1
            if any(kw in text_lower for kw in education_keywords):
                segments['Education'] += 1
            if any(kw in text_lower for kw in women_keywords):
                segments['Women'] += 1
        
        active_segments = sum(1 for count in segments.values() if count > 0)
        dominant_voice = max(segments.items(), key=lambda x: x[1])[0] if segments else 'None'
        
        segment_list = [{'segment': seg, 'count': count} for seg, count in 
                       sorted(segments.items(), key=lambda x: x[1], reverse=True)]
        
        # KPI 3: Narrative Velocity (FIXED)
        # Measure growth rate: (Today - Yesterday) / Yesterday using scraped_at
        from django.utils import timezone
        
        now = timezone.now()
        yesterday_start = now - timedelta(days=1)
        day_before_start = now - timedelta(days=2)
        
        # Count content scraped today (last 24 hours)
        today_tweets = [t for t in tweets if t.scraped_at >= yesterday_start]
        today_news = [n for n in news if n.scraped_at >= yesterday_start]
        today_count = len(today_tweets) + len(today_news)
        
        # Count content scraped yesterday (24-48 hours ago)
        yesterday_tweets = [t for t in tweets if day_before_start <= t.scraped_at < yesterday_start]
        yesterday_news = [n for n in news if day_before_start <= n.scraped_at < yesterday_start]
        yesterday_count = len(yesterday_tweets) + len(yesterday_news)
        
        # Calculate velocity = growth rate percentage
        if yesterday_count > 0:
            velocity_score = int(((today_count - yesterday_count) / yesterday_count) * 100)
            # Cap at reasonable bounds (-100 to +500)
            velocity_score = max(-100, min(500, velocity_score))
        else:
            velocity_score = 100 if today_count > 0 else 0
        
        # Get hashtag and topic data for trending analysis
        hashtag_data = ah.twitter_hashtags(today_tweets)
        topics_data = ah.news_topics(today_news)
        
        # Get fastest topic
        if hashtag_data.get('labels'):
            fastest_topic = hashtag_data['labels'][0]
        elif topics_data.get('labels'):
            fastest_topic = topics_data['labels'][0]
        else:
            fastest_topic = 'No trending topics'
        
        # Detect anomalies based on velocity threshold
        topics = {}
        for label in (hashtag_data.get('labels', []) or [])[:5]:
            # Anomalous if velocity exceeds 150% growth
            status = 'Anomalous' if velocity_score > 150 else 'Elevated' if velocity_score > 50 else 'Normal'
            topics[label] = {'velocity': velocity_score, 'status': status}
        
        return {
            'aggregated_sentiment': {
                'score': sentiment_score,
                'change_vs_yesterday': change_vs_yesterday,
                'trend': trend,
                'breakdown': {
                    'positive': tweet_pos + news_pos,
                    'neutral': tweet_neu + news_neu,
                    'negative': tweet_neg + news_neg
                },
                'platform_scores': {
                    'twitter': twitter_score,
                    'news': news_score
                }
            },
            'active_tribes': {
                'active_segments': active_segments,
                'dominant_voice': dominant_voice,
                'segments': segment_list
            },
            'narrative_velocity': {
                'overall_velocity': velocity_score,
                'fastest_topic': fastest_topic,
                'topics': topics
            }
        }
    
    def _calculate_reasoning(self, tweets, news):
        """KPI 4-5: The Reasoning (Trends & Comparison)"""
        
        # KPI 4: District-Wise Unrest Heatmap
        districts = [
            'Raipur', 'Bilaspur', 'Durg', 'Korba', 'Bastar', 
            'Rajnandgaon', 'Raigarh', 'Surguja', 'Janjgir-Champa',
            'Dantewada', 'Kanker', 'Kondagaon'
        ]
        
        district_data = {}
        negative_words = ['problem', 'crisis', 'protest', 'issue', 'complaint', 
                         'delay', 'poor', 'समस्या', 'विरोध', 'देरी']
        
        for district in districts:
            district_lower = district.lower()
            
            # Count mentions with negative sentiment
            negative_count = 0
            total_count = 0
            reasons = []
            
            for tweet in tweets:
                if district_lower in tweet.text.lower():
                    total_count += 1
                    if any(word in tweet.text.lower() for word in negative_words):
                        negative_count += 1
                        # Extract reason
                        for word in negative_words:
                            if word in tweet.text.lower():
                                reasons.append(word)
                                break
            
            for article in news:
                text = (article.title + ' ' + article.content[:300]).lower()
                if district_lower in text:
                    total_count += 1
                    if any(word in text for word in negative_words):
                        negative_count += 1
                        for word in negative_words:
                            if word in text:
                                reasons.append(word)
                                break
            
            # Calculate unrest score
            if total_count > 0:
                unrest_score = int((negative_count / total_count) * 100)
            else:
                unrest_score = 0
            
            # Determine severity
            if unrest_score >= 70:
                severity = 'high'
            elif unrest_score >= 40:
                severity = 'medium'
            else:
                severity = 'low'
            
            # Generate intelligent "why" explanation with detailed analysis
            why = self._generate_district_analysis(
                district, 
                unrest_score, 
                total_count, 
                negative_count, 
                reasons,
                tweets,
                news
            )
            
            district_data[district] = {
                'unrest_score': unrest_score,
                'severity': severity,
                'total_mentions': total_count,
                'negative_mentions': negative_count,
                'why': why
            }
        
        # KPI 5: Reasoning Matrix (FIXED) - Using proper sentiment analysis
        topics = ['Agriculture', 'Infrastructure', 'Health', 'Education', 'Employment']
        emotions = ['Positive', 'Neutral', 'Negative']
        
        topic_keywords = {
            'Agriculture': ['farmer', 'crop', 'paddy', 'agriculture', 'किसान', 'खेती', 'फसल'],
            'Infrastructure': ['road', 'bridge', 'infrastructure', 'सड़क', 'पुल', 'बुनियादी'],
            'Health': ['hospital', 'health', 'medical', 'doctor', 'स्वास्थ्य', 'अस्पताल', 'चिकित्सा'],
            'Education': ['school', 'education', 'teacher', 'student', 'शिक्षा', 'स्कूल', 'छात्र'],
            'Employment': ['job', 'employment', 'unemployment', 'work', 'रोजगार', 'नौकरी', 'बेरोजगारी']
        }
        
        matrix = {}
        justifications = []
        
        for topic in topics:
            matrix[topic] = {'Positive': 0, 'Neutral': 0, 'Negative': 0}
            
            keywords = topic_keywords.get(topic, [])
            
            # Analyze tweets with proper sentiment detection
            for tweet in tweets:
                text_lower = tweet.text.lower()
                if any(kw in text_lower for kw in keywords):
                    sentiment = self._analyze_sentiment(tweet.text)
                    matrix[topic][sentiment] += 1
            
            # Analyze news with proper sentiment detection
            for article in news:
                text = article.title + ' ' + article.content[:500]
                text_lower = text.lower()
                if any(kw in text_lower for kw in keywords):
                    sentiment = self._analyze_sentiment(text)
                    matrix[topic][sentiment] += 1
            
            # Generate justification with better analysis
            total = sum(matrix[topic].values())
            if total > 0:
                neg_pct = int((matrix[topic]['Negative'] / total) * 100)
                pos_pct = int((matrix[topic]['Positive'] / total) * 100)
                
                if neg_pct > 40:  # Significant negative sentiment
                    justifications.append({
                        'topic': topic,
                        'justification': f"{topic}: {neg_pct}% negative sentiment ({matrix[topic]['Negative']}/{total} mentions) indicates public concerns requiring attention"
                    })
                elif pos_pct > 50:  # Positive sentiment  
                    justifications.append({
                        'topic': topic,
                        'justification': f"{topic}: {pos_pct}% positive sentiment ({matrix[topic]['Positive']}/{total} mentions) shows effective initiatives"
                    })
        
        return {
            'district_unrest_heatmap': district_data,
            'reasoning_matrix': matrix,
            'justifications': justifications
        }
    
    def _generate_district_analysis(self, district, unrest_score, total_count, negative_count, reasons, tweets, news):
        """Generate intelligent, data-driven district analysis"""
        
        # Topic breakdown for this district
        topic_keywords = {
            'Agriculture': ['farmer', 'crop', 'paddy', 'agriculture', 'किसान', 'खेती', 'फसल', 'कृषि'],
            'Infrastructure': ['road', 'bridge', 'infrastructure', 'सड़क', 'पुल', 'बुनियादी', 'निर्माण'],
            'Healthcare': ['hospital', 'health', 'medical', 'doctor', 'स्वास्थ्य', 'अस्पताल', 'चिकित्सा', 'दवा'],
            'Education': ['school', 'education', 'teacher', 'student', 'शिक्षा', 'स्कूल', 'छात्र', 'पढ़ाई'],
            'Employment': ['job', 'employment', 'unemployment', 'work', 'रोजगार', 'नौकरी', 'बेरोजगारी'],
            'Water': ['water', 'drinking', 'scarcity', 'पानी', 'जल', 'पेयजल'],
            'Electricity': ['electricity', 'power', 'outage', 'बिजली', 'विद्युत'],
            'Corruption': ['corruption', 'bribe', 'scam', 'भ्रष्टाचार', 'घोटाला'],
            'Violence': ['violence', 'crime', 'assault', 'हिंसा', 'अपराध']
        }
        
        topic_counts = {topic: 0 for topic in topic_keywords}
        topic_negative = {topic: 0 for topic in topic_keywords}
        
        district_lower = district.lower()
        negative_words = ['problem', 'crisis', 'protest', 'issue', 'complaint', 'delay', 'poor', 'bad', 'worst',
                         'समस्या', 'विरोध', 'देरी', 'खराब', 'बुरा']
        
        # Analyze district-specific topics
        for tweet in tweets:
            if district_lower in tweet.text.lower():
                for topic, keywords in topic_keywords.items():
                    if any(kw in tweet.text.lower() for kw in keywords):
                        topic_counts[topic] += 1
                        if any(neg in tweet.text.lower() for neg in negative_words):
                            topic_negative[topic] += 1
        
        for article in news:
            text = (article.title + ' ' + article. content[:300]).lower()
            if district_lower in text:
                for topic, keywords in topic_keywords.items():
                    if any(kw in text for kw in keywords):
                        topic_counts[topic] += 1
                        if any(neg in text for neg in negative_words):
                            topic_negative[topic] += 1
        
        # Find top topics by mentions
        top_topics = sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        top_topics = [(topic, count) for topic, count in top_topics if count > 0]
        
        # Build intelligent explanation
        if unrest_score == 0:
            return f"{district} shows minimal unrest (0%) with only {total_count} monitored mentions. Currently stable."
        
        # Build explanation based on data
        parts = [f"{district} shows {unrest_score}% unrest severity ({negative_count}/{total_count} negative mentions)."]
        
        if top_topics:
            # Analyze each top topic
            topic_details = []
            for topic, count in top_topics:
                neg_count = topic_negative[topic]
                if neg_count > 0:
                    neg_pct = int((neg_count / count) * 100)
                    topic_details.append(f"{topic} ({neg_count}/{count} negative, {neg_pct}%)")
            
            if topic_details:
                parts.append(f"Key issues: {', '.join(topic_details)}.")
        
        # Severity assessment
        if unrest_score >= 50:
            parts.append("⚠️ HIGH ALERT: Requires immediate attention and policy intervention.")
        elif unrest_score >= 30:
            parts.append("⚡ ELEVATED: Multiple grievances detected, recommend proactive engagement.")
        elif unrest_score >= 15:
            parts.append("📊 MODERATE: Some concerns present, monitoring advised.")
        else:
            parts.append("✓ LOW: Generally stable with localized concerns.")
        
        # Add context if available
        if total_count > 100:
            parts.append(f"High discussion volume ({total_count} items) indicates strong public engagement.")
        elif total_count < 10:
            parts.append(f"Limited data ({total_count} items) - analysis may be preliminary.")
        
        return " ".join(parts)
    
    def _calculate_mitigation(self, tweets, news):
        """KPI 6: The Mitigation (Strategy & Context)"""
        
        # KPI 6: Institutional Gap Analysis
        departments = [
            'Public Works', 'Health', 'Education', 'Agriculture',
            'Police', 'Revenue', 'Forest', 'Energy'
        ]
        
        dept_keywords = {
            'Public Works': ['road', 'bridge', 'infrastructure', 'सड़क'],
            'Health': ['hospital', 'health', 'medical', 'स्वास्थ्य'],
            'Education': ['school', 'education', 'teacher', 'शिक्षा'],
            'Agriculture': ['farmer', 'crop', 'agriculture', 'किसान'],
            'Police': ['police', 'crime', 'security', 'पुलिस'],
            'Revenue': ['tax', 'revenue', 'payment', 'राजस्व'],
            'Forest': ['forest', 'wildlife', 'jungle', 'वन'],
            'Energy': ['electricity', 'power', 'energy', 'बिजली']
        }
        
        gap_data = {}
        priorities = []
        
        for dept in departments:
            keywords = dept_keywords.get(dept, [])
            
            # Public expectation (mentions of issues/complaints)
            public_mentions = 0
            complaint_keywords = ['problem', 'issue', 'complaint', 'need', 'समस्या']
            
            for tweet in tweets:
                text_lower = tweet.text.lower()
                if any(kw in text_lower for kw in keywords):
                    if any(ck in text_lower for ck in complaint_keywords):
                        public_mentions += 1
            
            for article in news:
                text_lower = (article.title + ' ' + article.content[:300]).lower()
                if any(kw in text_lower for kw in keywords):
                    if any(ck in text_lower for ck in complaint_keywords):
                        public_mentions += 1
            
            # Official communication (positive/neutral mentions)
            official_mentions = 0
            for article in news:
                text_lower = (article.title + ' ' + article.content[:300]).lower()
                if any(kw in text_lower for kw in keywords):
                    if not any(ck in text_lower for ck in complaint_keywords):
                        official_mentions += 1
            
            # Calculate gap using RATIO (FIXED) - not subtraction
            # Total mentions = all mentions of this department
            total_mentions = public_mentions + official_mentions
            
            # Gap Ratio = (Complaint Mentions / Total Mentions) * 100
            if total_mentions > 0:
                gap_percentage = int((public_mentions / total_mentions) * 100)
            else:
                gap_percentage = 0
            
            # Gap severity based on ratio
            if gap_percentage >= 70:
                gap_severity = 'Critical'
            elif gap_percentage >= 50:
                gap_severity = 'High'
            elif gap_percentage >= 30:
                gap_severity = 'Medium'
            else:
                gap_severity = 'Low'
            
            gap_data[dept] = {
                'public_complaints': public_mentions,
                'official_communication': official_mentions,
                'total_mentions': total_mentions,
                'gap_percentage': gap_percentage,
                'severity': gap_severity
            }
            
            # Prioritize departments with high complaint ratios and volume
            if gap_percentage >= 40 and total_mentions >= 3:  # At least 40% complaints with minimum volume
                priorities.append({
                    'department': dept,
                    'gap_percentage': gap_percentage,
                    'total_mentions': total_mentions,
                    'priority': 'High' if gap_percentage >= 60 else 'Medium'
                })
        
        # Sort priorities
        priorities.sort(key=lambda x: x['gap_percentage'], reverse=True)
        
        return {
            'institutional_gaps': gap_data,
            'high_priority_departments': priorities[:5]
        }
    
    def _calculate_additional(self, tweets, news):
        """KPI 7-11: Additional Strategic Insights"""
        
        # KPI 7: Unified Narrative Word Cloud (IMPROVED)
        # Get raw word clouds
        unified_words = ah.twitter_word_cloud(tweets)
        news_words = ah.news_word_cloud(news)
        
        # Define stopwords (English + Hindi)
        stopwords = {
            # English stopwords
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be', 
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 
            'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this', 
            'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they',
            'my', 'your', 'his', 'her', 'its', 'our', 'their', 'am', 'pm',
            # Hindi stopwords
            'के', 'का', 'की', 'में', 'से', 'को', 'पर', 'है', 'हैं', 'था', 
            'थी', 'थे', 'हो', 'और', 'या', 'एक', 'यह', 'वह', 'इस', 'उस',
            # Common URLs/handles
            'http', 'https', 'www', 'com', 'org', 'in', 'co'
        }
        
        # Combine word frequencies with stopword filtering
        combined_words = {}
        for word_data in unified_words.get('words', []):
            word = word_data['text'].lower()
            # Filter: length > 2, not a stopword, not pure numbers
            if len(word) > 2 and word not in stopwords and not word.isdigit():
                combined_words[word] = word_data['value']
        
        for word_data in news_words.get('words', []):
            word = word_data['text'].lower()
            if len(word) > 2 and word not in stopwords and not word.isdigit():
                if word in combined_words:
                    combined_words[word] += word_data['value']
                else:
                    combined_words[word] = word_data['value']
        
        # Sort and get top 50 with better filtering
        sorted_words = sorted(combined_words.items(), key=lambda x: x[1], reverse=True)[:50]
        unified_wordcloud = [{'text': word, 'value': count} for word, count in sorted_words if count > 1]
        
        # KPI 8: Issue Intensity Index (FIXED) - Platform Balanced
        from django.utils import timezone
        
        now = timezone.now()
        
        # Calculate real timeline for last 7 days using scraped_at
        timeline_labels = []
        timeline_data = []
        timeline_anomalies = []
        
        # Collect intensity for each day
        daily_intensities = []
        for i in range(6, -1, -1):  # Last 7 days (6 days ago to today)
            day_start = now - timedelta(days=i+1)
            day_end = now - timedelta(days=i)
            
            # Get content for this day
            day_tweets = [t for t in tweets if day_start <= t.scraped_at < day_end]
            day_news = [n for n in news if day_start <= n.scraped_at < day_end]
            
            # Twitter Intensity: Volume + Engagement
            tweet_volume = len(day_tweets)
            tweet_engagement = sum(t.retweet_count + t.favorite_count for t in day_tweets)
            avg_tweet_engagement = tweet_engagement / len(day_tweets) if day_tweets else 0
            
            # Normalize Twitter metrics (0-50 each)
            twitter_volume_score = min(50, tweet_volume)
            twitter_engagement_score = min(50, int(avg_tweet_engagement / 2))
            twitter_intensity = twitter_volume_score + twitter_engagement_score
            
            # News Intensity: Volume + Reach (weighted by number of mentions)
            news_volume = len(day_news)
            # News intensity proxy: Volume × average content length (proxy for depth)
            avg_news_depth = sum(len(n.content) for n in day_news) / len(day_news) if day_news else 0
            news_depth_score = min(50, int(avg_news_depth / 100))  # Normalize by 100 chars
            
            news_volume_score = min(50, news_volume)
            news_intensity = news_volume_score + news_depth_score
            
            # Combine with equal weighting (50/50)
            combined_intensity = int((twitter_intensity + news_intensity) / 2)
            
            daily_intensities.append(combined_intensity)
            timeline_data.append(combined_intensity)
            timeline_labels.append(day_end.strftime('%b %d'))
        
        # Calculate current intensity (today)
        intensity_score = timeline_data[-1] if timeline_data else 0
        
        # Detect anomalies: intensity > 1.5x average
        avg_intensity = sum(daily_intensities) / len(daily_intensities) if daily_intensities else 0
        anomaly_threshold = avg_intensity * 1.5
        
        for intensity in daily_intensities:
            timeline_anomalies.append(intensity > anomaly_threshold)
        
        intensity_timeline = {
            'labels': timeline_labels,
            'data': timeline_data,
            'anomalies': timeline_anomalies,
            'current': intensity_score,
            'average': int(avg_intensity)
        }
        
        # KPI 9: Governance Risk Composite Score (FIXED - Platform Balanced)
        tweet_sentiment = ah.twitter_sentiment(tweets)
        news_sentiment = ah.news_sentiment(news)
        
        # Calculate negative sentiment percentage per platform
        tweet_total = sum(tweet_sentiment['data'])
        news_total = sum(news_sentiment['data'])
        
        # Twitter negative sentiment %
        twitter_neg_pct = int((tweet_sentiment['data'][2] / tweet_total) * 100) if tweet_total > 0 else 0
        
        # News negative sentiment %
        news_neg_pct = int((news_sentiment['data'][2] / news_total) * 100) if news_total > 0 else 0
        
        # Average negative sentiment (platform balanced)
        negative_sentiment_pct = int((twitter_neg_pct + news_neg_pct) / 2)
        
        # Grievance keywords (Twitter only has engagement)
        grievance_keywords = ['complaint', 'problem', 'protest', 'issue', 'समस्या']
        tweet_grievance = sum(1 for t in tweets if any(kw in t.text.lower() for kw in grievance_keywords))
        news_grievance = sum(1 for n in news if any(kw in (n.title + ' ' + n.content[:300]).lower() for kw in grievance_keywords))
        
        # Platform-balanced grievance percentage
        twitter_grievance_pct = int((tweet_grievance / len(tweets)) * 100) if tweets else 0
        news_grievance_pct = int((news_grievance / len(news)) * 100) if news else 0
        grievance_pct = int((twitter_grievance_pct + news_grievance_pct) / 2)
        
        # Corruption keywords (both platforms)
        corruption_keywords = ['corruption', 'bribe', 'scam', 'भ्रष्टाचार']
        tweet_corruption = sum(1 for t in tweets if any(kw in t.text.lower() for kw in corruption_keywords))
        news_corruption = sum(1 for n in news if any(kw in (n.title + ' ' + n.content[:300]).lower() for kw in corruption_keywords))
        
        twitter_corruption_pct = int((tweet_corruption / len(tweets)) * 100) if tweets else 0
        news_corruption_pct = int((news_corruption / len(news)) * 100) if news else 0
        corruption_pct = int((twitter_corruption_pct + news_corruption_pct) / 2)
        
        # Composite risk score (weighted average)
        risk_score = int((negative_sentiment_pct * 0.4) + (grievance_pct * 0.3) + 
                        (corruption_pct * 0.3))
        
        risk_level = 'High' if risk_score >= 60 else 'Medium' if risk_score >= 30 else 'Low'
        
        # KPI 10: Positive Narrative Amplification Ratio (FIXED - Platform Balanced)
        # Calculate positive ratio per platform
        twitter_positive = tweet_sentiment['data'][0]
        twitter_total = sum(tweet_sentiment['data'])
        twitter_positive_ratio = int((twitter_positive / twitter_total) * 100) if twitter_total > 0 else 50
        
        news_positive = news_sentiment['data'][0]
        news_total = sum(news_sentiment['data'])
        news_positive_ratio = int((news_positive / news_total) * 100) if news_total > 0 else 50
        
        # Average the two platforms (equal weighting)
        positive_ratio = int((twitter_positive_ratio + news_positive_ratio) / 2)
        
        effectiveness = 'Excellent' if positive_ratio >= 60 else 'Good' if positive_ratio >= 40 else 'Needs Improvement'
        
        # KPI 11: Media vs Social Sentiment Divergence
        # Calculate average sentiment for each
        def calc_avg_sentiment(sentiment_data):
            pos, neu, neg = sentiment_data['data']
            total = pos + neu + neg
            if total == 0:
                return 50
            return int((pos * 100 + neu * 50) / total)
        
        news_avg_sentiment = calc_avg_sentiment(news_sentiment)
        twitter_avg_sentiment = calc_avg_sentiment(tweet_sentiment)
        
        divergence_score = abs(news_avg_sentiment - twitter_avg_sentiment)
        stability = 'Stable' if divergence_score < 15 else 'Moderate Divergence' if divergence_score < 30 else 'High Divergence'
        
        return {
            'unified_wordcloud': unified_wordcloud,
            'issue_intensity': {
                'score': intensity_score,
                'timeline': intensity_timeline
            },
            'governance_risk': {
                'composite_score': risk_score,
                'risk_level': risk_level,
                'factors': {
                    'negative_sentiment': negative_sentiment_pct,
                    'grievances': grievance_pct,
                    'corruption_mentions': corruption_pct
                },
                'platform_breakdown': {
                    'twitter': {
                        'negative_pct': twitter_neg_pct,
                        'grievance_pct': twitter_grievance_pct,
                        'corruption_pct': twitter_corruption_pct
                    },
                    'news': {
                        'negative_pct': news_neg_pct,
                        'grievance_pct': news_grievance_pct,
                        'corruption_pct': news_corruption_pct
                    }
                }
            },
            'positive_amplification': {
                'ratio': positive_ratio,
                'effectiveness': effectiveness,
                'platform_breakdown': {
                    'twitter': twitter_positive_ratio,
                    'news': news_positive_ratio
                },
                'counts': {
                    'twitter_positive': twitter_positive,
                    'twitter_total': twitter_total,
                    'news_positive': news_positive,
                    'news_total': news_total
                }
            },
            'media_social_divergence': {
                'divergence_score': divergence_score,
                'stability': stability,
                'news_sentiment': news_avg_sentiment,
                'social_sentiment': twitter_avg_sentiment
            }
        }

# ============================================
# REAL-TIME MONITORING VIEWS
# ============================================

@never_cache
def realtime_dashboard(request):
    """Render the real-time monitoring dashboard"""
    response = render(request, 'dashboard/realtime.html')
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response


class RealTimeSearchView(APIView):
    """Real-time keyword search - fetches data from Twitter and Google News"""
    
    def post(self, request):
        from twitter.realtime_twitter_scraper import fetch_realtime_tweets
        from news.realtime_news_scraper import fetch_realtime_news
        from .realtime_analytics import RealTimeAnalytics
        import time
        
        try:
            keyword = request.data.get('keyword', '').strip()
            
            if not keyword:
                return Response({'error': 'Keyword is required'}, status=400)
            
            # 5-minute cache for realtime dashboard results per keyword
            cache_key = f"realtime_search:{keyword.lower()}"
            cached_response = cache.get(cache_key)
            if cached_response:
                return Response(cached_response)
            
            # 1) Fetch realtime data from external scrapers
            twitter_results = fetch_realtime_tweets(keyword, max_results=5) or {}
            time.sleep(2)
            news_results = fetch_realtime_news(keyword, max_results=15) or {}

            # 2) Fallback for tweets: if realtime has no tweets,
            #    pull latest matching tweets from our database (by scraped_at)
            from twitter.models import Tweet
            from django.db.models import Q

            tweet_list = twitter_results.get('tweets') or []
            if not tweet_list:
                tweet_q = Q()
                for kw in [keyword.lower(), keyword.upper(), keyword.capitalize()]:
                    tweet_q |= Q(text__icontains=kw)

                db_tweets = (
                    Tweet.objects
                    .filter(tweet_q)
                    .order_by('-scraped_at')[:20]
                )

                tweet_list = [{
                    'username': t.username,
                    'author': t.username,
                    'text': t.text,
                    'engagement': (
                        t.retweet_count
                        + t.favorite_count
                        + getattr(t, 'reply_count', 0)
                    ),
                    'retweet_count': t.retweet_count,
                    'favorite_count': t.favorite_count,
                    'likes': t.favorite_count,
                    'reply_count': getattr(t, 'reply_count', 0),
                    'quote_count': getattr(t, 'quote_count', 0),
                    'url': t.url,
                    'created_at': (
                        t.created_at.isoformat()
                        if t.created_at and hasattr(t.created_at, 'isoformat')
                        else str(t.created_at) if t.created_at else None
                    ),
                    'scraped_at': (
                        t.scraped_at.isoformat()
                        if t.scraped_at and hasattr(t.scraped_at, 'isoformat')
                        else str(t.scraped_at) if t.scraped_at else None
                    ),
                } for t in db_tweets]

                twitter_results = {
                    'tweets': tweet_list,
                    'count': len(tweet_list),
                    'source': 'db_fallback',
                    # stats optional; frontend is defensive
                    'stats': {
                        'saved': 0,
                        'duplicates': 0,
                    },
                }

            # 3) Fallback for news: if realtime has no articles,
            #    pull latest matching news from our database (by scraped_at)
            from news.models import NewsArticle

            article_list = news_results.get('articles') or []
            if not article_list:
                news_q = Q()
                for kw in [keyword.lower(), keyword.upper(), keyword.capitalize()]:
                    news_q |= Q(title__icontains=kw) | Q(content__icontains=kw)

                db_news = (
                    NewsArticle.objects
                    .filter(news_q)
                    .order_by('-scraped_at')[:20]
                )

                article_list = [{
                    'title': n.title,
                    'content': (
                        n.content[:300] + '...'
                        if n.content and len(n.content) > 300
                        else n.content
                    ),
                    'url': n.url,
                    'keyword': n.keyword,
                    'source': getattr(n, 'source', None) or n.keyword or 'News',
                    'publish_date': (
                        n.publish_date.isoformat()
                        if n.publish_date and hasattr(n.publish_date, 'isoformat')
                        else str(n.publish_date) if n.publish_date else None
                    ),
                    'scraped_at': (
                        n.scraped_at.isoformat()
                        if n.scraped_at and hasattr(n.scraped_at, 'isoformat')
                        else str(n.scraped_at) if n.scraped_at else None
                    ),
                } for n in db_news]

                news_results = {
                    'articles': article_list,
                    'count': len(article_list),
                    'source': 'db_fallback',
                    'stats': {
                        'saved': 0,
                        'duplicates': 0,
                    },
                }

            # 4) Calculate KPIs over ALL stored data for the keyword: the
            #    just-fetched realtime items plus the historical dataset.
            analytics = RealTimeAnalytics(keyword, realtime_only=False)
            dashboard_data = analytics.get_complete_dashboard_data()

            response_payload = {
                'success': True,
                'keyword': keyword,
                'twitter': twitter_results,
                'news': news_results,
                'analytics': dashboard_data
            }

            cache.set(cache_key, response_payload, 60 * 5)
            return Response(response_payload)
        except Exception as e:
            return Response({'error': str(e)}, status=500)

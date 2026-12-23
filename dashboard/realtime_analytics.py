# """
# Real-Time Analytics for Monitoring Dashboard
# New 7 KPIs for instant situational awareness
# """

# from datetime import datetime, timedelta
# from django.db.models import Count, Sum, Avg, Q
# from django.utils import timezone
# from twitter.models import Tweet
# from news.models import NewsArticle
# import re
# from collections import Counter
# import json


# class RealTimeAnalytics:
#     """
#     Analytics engine for real-time monitoring dashboard
#     7 Critical KPIs for immediate situational awareness
#     """
    
#     def __init__(self, keyword, realtime_only=False):
#         self.keyword = keyword
#         self.keyword_variations = self._get_keyword_variations(keyword)
#         self.now = timezone.now()
#         self.realtime_only = realtime_only
        
#         # For realtime mode, only use data from last 2 minutes (just fetched)
#         if realtime_only:
#             self.realtime_threshold = self.now - timedelta(minutes=2)
    
#     def _get_keyword_variations(self, keyword):
#         """Generate keyword variations for better matching"""
#         return [keyword.lower(), keyword.upper(), keyword.capitalize()]
    
#     def _get_tweet_query(self):
#         """Build query filter for tweets (text field only)"""
#         query = Q()
#         for variation in self.keyword_variations:
#             query |= Q(text__icontains=variation)
        
#         # If realtime_only mode AND threshold exists, filter by time
#         if self.realtime_only and self.realtime_threshold:
#             query &= Q(scraped_at__gte=self.realtime_threshold)
        
#         return query
    
#     def _get_news_query(self):
#         """Build query filter for news (title and content fields)"""
#         query = Q()
#         for variation in self.keyword_variations:
#             query |= Q(title__icontains=variation) | Q(content__icontains=variation)
        
#         # If realtime_only mode AND threshold exists, filter by time
#         if self.realtime_only and self.realtime_threshold:
#             query &= Q(scraped_at__gte=self.realtime_threshold)
        
#         return query
    
#     def _analyze_sentiment(self, text):
#         """
#         Analyze sentiment of text
#         Returns: positive, negative, or neutral
#         """
#         text_lower = text.lower()
        
#         positive_words = ['good', 'great', 'excellent', 'happy', 'best', 'love', 'wonderful',  
#                          'awesome', 'progress', 'development', 'success', 'improved', 'better']
#         negative_words = ['bad', 'worst', 'terrible', 'hate', 'poor', 'sad', 'angry',  
#                          'corruption', 'problem', 'crisis', 'failure', 'scam', 'fraud', 'issue']
        
#         positive_count = sum(1 for word in positive_words if word in text_lower)
#         negative_count = sum(1 for word in negative_words if word in text_lower)
        
#         if positive_count > negative_count:
#             return 'positive'
#         elif negative_count > positive_count:
#             return 'negative'
#         return 'neutral'
    
#     # ============================================
#     # KPI 1: TOTAL ACTIVITY VOLUME
#     # ============================================
#     def get_total_activity_volume(self):
#         """
#         Formula: TotalVolume = TotalTweets + TotalNews
#         Simple count of all mentions
#         """
#         tweet_query = self._get_tweet_query()
#         news_query = self._get_news_query()
        
#         total_tweets = Tweet.objects.filter(tweet_query).count()
#         total_news = NewsArticle.objects.filter(news_query).count()
#         total_volume = total_tweets + total_news
        
#         return {
#             'tweets': total_tweets,
#             'news': total_news,
#             'total': total_volume,
#             'message': f'Total conversation size: {total_volume} items'
#         }
    
#     # ============================================
#     # KPI 2: SENTIMENT DISTRIBUTION
#     # ============================================
#     def get_sentiment_distribution(self):
#         """
#         Formula: 
#         Positive% = (Positive / TotalVolume) × 100
#         Negative% = (Negative / TotalVolume) × 100
#         Neutral% = 100 - (Positive% + Negative%)
#         """
#         tweet_query = self._get_tweet_query()
#         news_query = self._get_news_query()
        
#         tweets = Tweet.objects.filter(tweet_query)
#         news = NewsArticle.objects.filter(news_query)
        
#         sentiments = {'positive': 0, 'negative': 0, 'neutral': 0}
#         total = 0
        
#         # Analyze tweets
#         for tweet in tweets:
#             sentiment = self._analyze_sentiment(tweet.text)
#             sentiments[sentiment] += 1
#             total += 1
        
#         # Analyze news
#         for article in news:
#             text = f"{article.title} {article.content}"
#             sentiment = self._analyze_sentiment(text)
#             sentiments[sentiment] += 1
#             total += 1
        
#         if total == 0:
#             return {
#                 'positive': 0,
#                 'negative': 0,
#                 'neutral': 0,
#                 'positive_pct': 0,
#                 'negative_pct': 0,
#                 'neutral_pct': 0,
#                 'total': 0,
#                 'message': 'No data available'
#             }
        
#         positive_pct = int((sentiments['positive'] / total) * 100)
#         negative_pct = int((sentiments['negative'] / total) * 100)
#         neutral_pct = 100 - (positive_pct + negative_pct)
        
#         # Determine if issue is hostile
#         is_hostile = negative_pct > 50
        
#         return {
#             'positive': sentiments['positive'],
#             'negative': sentiments['negative'],
#             'neutral': sentiments['neutral'],
#             'positive_pct': positive_pct,
#             'negative_pct': negative_pct,
#             'neutral_pct': neutral_pct,
#             'total': total,
#             'is_hostile': is_hostile,
#             'message': 'Issue is hostile' if is_hostile else 'Sentiment is balanced'
#         }
    
#     # ============================================
#     # KPI 3: DISTRICT CONCENTRATION INDEX
#     # ============================================
#     def get_district_concentration(self):
#         """
#         Formula: DistrictShare = MentionsDistrict / TotalVolume
#         Returns top 3 districts with mention counts
#         """
#         tweet_query = self._get_tweet_query()
#         news_query = self._get_news_query()
        
#         # Chhattisgarh districts
#         districts = [
#             'Raipur', 'Bilaspur', 'Durg', 'Rajnandgaon', 'Korba', 'Raigarh',
#             'Janjgir-Champa', 'Surguja', 'Bastar', 'Dantewada', 'Kanker',
#             'Jagdalpur', 'Kondagaon', 'Narayanpur', 'Bijapur', 'Sukma'
#         ]
        
#         # Get total volume
#         total_volume = Tweet.objects.filter(tweet_query).count() + \
#                       NewsArticle.objects.filter(news_query).count()
        
#         if total_volume == 0:
#             return {
#                 'top_districts': [],
#                 'total_volume': 0,
#                 'message': 'No district data available'
#             }
        
#         district_data = []
        
#         for district in districts:
#             # Count mentions in tweets and news
#             tweet_mentions = Tweet.objects.filter(
#                 tweet_query,
#                 text__icontains=district
#             ).count()
            
#             news_mentions = NewsArticle.objects.filter(
#                 news_query,
#                 Q(title__icontains=district) | Q(content__icontains=district)
#             ).count()
            
#             total_mentions = tweet_mentions + news_mentions
            
#             if total_mentions > 0:
#                 share_pct = int((total_mentions / total_volume) * 100)
#                 district_data.append({
#                     'district': district,
#                     'mentions': total_mentions,
#                     'share_pct': share_pct
#                 })
        
#         # Sort by mentions and get top 3
#         district_data.sort(key=lambda x: x['mentions'], reverse=True)
#         top_3 = district_data[:3]
        
#         message = f"Poverty discussion highest in {top_3[0]['district']}" if top_3 else "No district concentration found"
        
#         return {
#             'top_districts': top_3,
#             'total_volume': total_volume,
#             'message': message
#         }
    
#     # ============================================
#     # KPI 4: ISSUE CLUSTER DETECTION
#     # ============================================
#     def get_issue_clusters(self):
#         """
#         Extract top 2-3 word phrases ranked by frequency
#         Formula: ClusterScore = Frequency
#         """
#         tweet_query = self._get_tweet_query()
#         news_query = self._get_news_query()
        
#         tweets = Tweet.objects.filter(tweet_query)
#         news = NewsArticle.objects.filter(news_query)
        
#         # Extract 2-3 word phrases
#         phrase_freq = Counter()
        
#         for tweet in tweets:
#             # Extract bigrams and trigrams
#             words = re.findall(r'\b\w+\b', tweet.text.lower())
#             for i in range(len(words) - 1):
#                 bigram = f"{words[i]} {words[i+1]}"
#                 if len(bigram) > 5:  # Filter very short phrases
#                     phrase_freq[bigram] += 1
#             for i in range(len(words) - 2):
#                 trigram = f"{words[i]} {words[i+1]} {words[i+2]}"
#                 if len(trigram) > 8:
#                     phrase_freq[trigram] += 1
        
#         for article in news:
#             text = f"{article.title} {article.content}"
#             words = re.findall(r'\b\w+\b', text.lower())
#             for i in range(len(words) - 1):
#                 bigram = f"{words[i]} {words[i+1]}"
#                 if len(bigram) > 5:
#                     phrase_freq[bigram] += 1
#             for i in range(len(words) - 2):
#                 trigram = f"{words[i]} {words[i+1]} {words[i+2]}"
#                 if len(trigram) > 8:
#                     phrase_freq[trigram] += 1
        
#         # Filter out common stop phrases
#         stop_phrases = ['of the', 'in the', 'to the', 'for the', 'on the']
#         filtered_phrases = [(p, c) for p, c in phrase_freq.most_common(20) 
#                            if p not in stop_phrases and not any(sw in p for sw in ['http', 'https', 'www'])]
        
#         # Get top 3 clusters
#         top_clusters = [
#             {'phrase': phrase, 'frequency': count, 'score': count}
#             for phrase, count in filtered_phrases[:3]
#         ]
        
#         message = "What exactly is the issue? " + (top_clusters[0]['phrase'] if top_clusters else "No clear clusters")
        
#         return {
#             'clusters': top_clusters,
#             'total_phrases': len(filtered_phrases),
#             'message': message
#         }
    
#     # ============================================
#     # KPI 5: RISK TAG DETECTION
#     # ============================================
#     def get_risk_tags(self):
#         """
#         Predefined governance-sensitive keywords detection
#         Formula: RiskCount = Number of posts containing sensitive keywords
#         Keywords: protest, corruption, scam, hunger, death, negligence, hospital, violence
#         """
#         tweet_query = self._get_tweet_query()
#         news_query = self._get_news_query()
        
#         # Sensitive keywords
#         risk_keywords = [
#             'protest', 'corruption', 'scam', 'hunger', 'death', 
#             'negligence', 'hospital', 'violence', 'fraud', 'bribe',
#             'riot', 'crisis', 'emergency', 'failure'
#         ]
        
#         tweets = Tweet.objects.filter(tweet_query)
#         news = NewsArticle.objects.filter(news_query)
        
#         risk_count = 0
#         keyword_breakdown = Counter()
#         risky_items = []
        
#         # Check tweets
#         for tweet in tweets:
#             text_lower = tweet.text.lower()
#             found_risks = [kw for kw in risk_keywords if kw in text_lower]
#             if found_risks:
#                 risk_count += 1
#                 keyword_breakdown.update(found_risks)
#                 risky_items.append({
#                     'type': 'tweet',
#                     'text': tweet.text[:100] + '...',
#                     'keywords': found_risks
#                 })
        
#         # Check news
#         for article in news:
#             text = f"{article.title} {article.content}".lower()
#             found_risks = [kw for kw in risk_keywords if kw in text]
#             if found_risks:
#                 risk_count += 1
#                 keyword_breakdown.update(found_risks)
#                 risky_items.append({
#                     'type': 'news',
#                     'text': article.title[:100] + '...',
#                     'keywords': found_risks
#                 })
        
#         # Determine alert level
#         threshold_critical = 10
#         threshold_high = 5
#         threshold_medium = 2
        
#         if risk_count >= threshold_critical:
#             alert_status = 'CRITICAL'
#             color = '#e74c3c'
#         elif risk_count >= threshold_high:
#             alert_status = 'HIGH'
#             color = '#f39c12'
#         elif risk_count >= threshold_medium:
#             alert_status = 'MEDIUM'
#             color = '#f9ca24'
#         else:
#             alert_status = 'LOW'
#             color = '#27ae60'
        
#         return {
#             'risk_count': risk_count,
#             'alert_status': alert_status,
#             'color': color,
#             'top_keywords': [{'keyword': kw, 'count': cnt} for kw, cnt in keyword_breakdown.most_common(5)],
#             'risky_items': risky_items[:5],  # Top 5 risky items
#             'message': f'{alert_status} risk detected with {risk_count} sensitive mentions'
#         }
    
#     # ============================================
#     # KPI 6: ENGAGEMENT INTENSITY SCORE
#     # ============================================
#     def get_engagement_intensity(self):
#         """
#         Twitter only engagement metrics
#         Formula: AvgEngagement = (TotalLikes + Retweets + Replies) / TotalTweets
#         """
#         tweet_query = self._get_tweet_query()
#         tweets = Tweet.objects.filter(tweet_query)
        
#         total_tweets = tweets.count()
        
#         if total_tweets == 0:
#             return {
#                 'avg_engagement': 0,
#                 'total_likes': 0,
#                 'total_retweets': 0,
#                 'total_replies': 0,
#                 'total_tweets': 0,
#                 'is_trending': False,
#                 'message': 'No tweet data available'
#             }
        
#         total_likes = sum(tweet.favorite_count for tweet in tweets)
#         total_retweets = sum(tweet.retweet_count for tweet in tweets)
#         total_replies = sum(tweet.reply_count for tweet in tweets)
        
#         total_engagement = total_likes + total_retweets + total_replies
#         avg_engagement = round(total_engagement / total_tweets, 2)
        
#         # Check if gaining traction
#         is_trending = avg_engagement > 10  # Threshold for "gaining traction"
        
#         return {
#             'avg_engagement': avg_engagement,
#             'total_likes': total_likes,
#             'total_retweets': total_retweets,
#             'total_replies': total_replies,
#             'total_tweets': total_tweets,
#             'total_engagement': total_engagement,
#             'is_trending': is_trending,
#             'message': 'Issue is gaining traction!' if is_trending else 'Low engagement'
#         }
    
#     # ============================================
#     # KPI 7: PUBLIC VS OFFICIAL GAP RATIO
#     # ============================================
#     def get_public_vs_official_gap(self):
#         """
#         Formula: GapRatio = PublicMentions / (PublicMentions + OfficialMentions)
#         High gap = communication vacuum
#         """
#         tweet_query = self._get_tweet_query()
#         tweets = Tweet.objects.filter(tweet_query)
        
#         # Official account indicators
#         official_indicators = ['cmo', 'gov', 'official', 'ministry', 'minister', 
#                              'collector', 'district', 'dept', 'police']
        
#         public_mentions = 0
#         official_mentions = 0
        
#         for tweet in tweets:
#             username_lower = tweet.username.lower()
            
#             # Check if official account
#             is_official = any(indicator in username_lower for indicator in official_indicators)
            
#             if is_official:
#                 official_mentions += 1
#             else:
#                 public_mentions += 1
        
#         total_mentions = public_mentions + official_mentions
        
#         if total_mentions == 0:
#             return {
#                 'public_mentions': 0,
#                 'official_mentions': 0,
#                 'gap_ratio': 0,
#                 'gap_percentage': 0,
#                 'status': 'NO DATA',
#                 'color': '#95a5a6',
#                 'message': 'No data to calculate gap'
#             }
        
#         gap_ratio = round(public_mentions / total_mentions, 2)
#         gap_percentage = int(gap_ratio * 100)
        
#         # Determine communication vacuum status
#         if gap_percentage >= 90:
#             status = 'CRITICAL'
#             color = '#e74c3c'
#             message = 'Severe communication vacuum - officials silent'
#         elif gap_percentage >= 75:
#             status = 'HIGH'
#             color = '#f39c12'
#             message = 'Communication gap detected'
#         elif gap_percentage >= 60:
#             status = 'MODERATE'
#             color = '#f9ca24'
#             message = 'Some official response present'
#         else:
#             status = 'BALANCED'
#             color = '#27ae60'
#             message = 'Good balance of public and official communication'
        
#         return {
#             'public_mentions': public_mentions,
#             'official_mentions': official_mentions,
#             'total_mentions': total_mentions,
#             'gap_ratio': gap_ratio,
#             'gap_percentage': gap_percentage,
#             'status': status,
#             'color': color,
#             'message': message
#         }
    
#     # ============================================
#     # COMPLETE DASHBOARD DATA
#     # ============================================
#     def get_complete_dashboard_data(self):
#         """
#         Get all 7 simplified KPIs for the dashboard
#         """
#         return {
#             'keyword': self.keyword,
#             'timestamp': self.now.isoformat(),
#             'total_volume': self.get_total_activity_volume(),
#             'sentiment': self.get_sentiment_distribution(),
#             'districts': self.get_district_concentration(),
#             'clusters': self.get_issue_clusters(),
#             'risk': self.get_risk_tags(),
#             'engagement': self.get_engagement_intensity(),
#             'gap': self.get_public_vs_official_gap()
#         }



"""
Real-Time Analytics for Monitoring Dashboard
New 7 KPIs for instant situational awareness
"""

from datetime import datetime, timedelta
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from twitter.models import Tweet
from news.models import NewsArticle
import re
from collections import Counter
import json


class RealTimeAnalytics:
    """
    Analytics engine for real-time monitoring dashboard
    7 Critical KPIs for immediate situational awareness
    """
    
    def __init__(self, keyword, realtime_only=False):
        self.keyword = keyword
        self.keyword_variations = self._get_keyword_variations(keyword)
        self.now = timezone.now()
        self.realtime_only = realtime_only
        self.using_fallback = False
        
        # For realtime mode, only use data from last 2 minutes (just fetched)
        if realtime_only:
            self.realtime_threshold = self.now - timedelta(minutes=2)
            # No fallback_threshold — fallback uses ALL available DB data
    
    def _get_keyword_variations(self, keyword):
        """Generate keyword variations for better matching"""
        return [keyword.lower(), keyword.upper(), keyword.capitalize()]
    
    def _get_tweet_query(self):
        """Build query filter for tweets (text field only)"""
        query = Q()
        for variation in self.keyword_variations:
            query |= Q(text__icontains=variation)
        
        # If realtime_only mode AND threshold exists, filter by time
        if self.realtime_only and hasattr(self, 'realtime_threshold'):
            # First check if real-time data exists
            realtime_query = query & Q(scraped_at__gte=self.realtime_threshold)
            if Tweet.objects.filter(realtime_query).exists():
                return realtime_query
            else:
                # Fallback: return ALL DB data matching keyword (no time limit)
                self.using_fallback = True
                return query
        
        return query

    def _get_news_query(self):
        """Build query filter for news (title and content fields)"""
        query = Q()
        for variation in self.keyword_variations:
            query |= Q(title__icontains=variation) | Q(content__icontains=variation)
        
        # If realtime_only mode AND threshold exists, filter by time
        if self.realtime_only and hasattr(self, 'realtime_threshold'):
            # First check if real-time data exists
            realtime_query = query & Q(scraped_at__gte=self.realtime_threshold)
            if NewsArticle.objects.filter(realtime_query).exists():
                return realtime_query
            else:
                # Fallback: return ALL DB data matching keyword (no time limit)
                return query
        
        return query

    def _analyze_sentiment(self, text):
        """
        Analyze sentiment of text
        Returns: positive, negative, or neutral
        """
        text_lower = text.lower()
        
        positive_words = ['good', 'great', 'excellent', 'happy', 'best', 'love', 'wonderful',  
                         'awesome', 'progress', 'development', 'success', 'improved', 'better']
        negative_words = ['bad', 'worst', 'terrible', 'hate', 'poor', 'sad', 'angry',  
                         'corruption', 'problem', 'crisis', 'failure', 'scam', 'fraud', 'issue']
        
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            return 'positive'
        elif negative_count > positive_count:
            return 'negative'
        return 'neutral'
    
    # ============================================
    # KPI 1: TOTAL ACTIVITY VOLUME
    # ============================================
    def get_total_activity_volume(self):
        """
        Formula: TotalVolume = TotalTweets + TotalNews
        Simple count of all mentions
        """
        tweet_query = self._get_tweet_query()
        news_query = self._get_news_query()
        
        total_tweets = Tweet.objects.filter(tweet_query).count()
        total_news = NewsArticle.objects.filter(news_query).count()
        total_volume = total_tweets + total_news
        
        return {
            'tweets': total_tweets,
            'news': total_news,
            'total': total_volume,
            'message': f'Total conversation size: {total_volume} items'
        }
    
    # ============================================
    # KPI 2: SENTIMENT DISTRIBUTION
    # ============================================
    def get_sentiment_distribution(self):
        """
        Formula: 
        Positive% = (Positive / TotalVolume) × 100
        Negative% = (Negative / TotalVolume) × 100
        Neutral% = 100 - (Positive% + Negative%)
        """
        tweet_query = self._get_tweet_query()
        news_query = self._get_news_query()
        
        tweets = Tweet.objects.filter(tweet_query)
        news = NewsArticle.objects.filter(news_query)
        
        sentiments = {'positive': 0, 'negative': 0, 'neutral': 0}
        total = 0
        
        # Analyze tweets
        for tweet in tweets:
            sentiment = self._analyze_sentiment(tweet.text)
            sentiments[sentiment] += 1
            total += 1
        
        # Analyze news
        for article in news:
            text = f"{article.title} {article.content}"
            sentiment = self._analyze_sentiment(text)
            sentiments[sentiment] += 1
            total += 1
        
        if total == 0:
            return {
                'positive': 0,
                'negative': 0,
                'neutral': 0,
                'positive_pct': 0,
                'negative_pct': 0,
                'neutral_pct': 0,
                'total': 0,
                'message': 'No data available'
            }
        
        positive_pct = int((sentiments['positive'] / total) * 100)
        negative_pct = int((sentiments['negative'] / total) * 100)
        neutral_pct = 100 - (positive_pct + negative_pct)
        
        # Determine if issue is hostile
        is_hostile = negative_pct > 50
        
        return {
            'positive': sentiments['positive'],
            'negative': sentiments['negative'],
            'neutral': sentiments['neutral'],
            'positive_pct': positive_pct,
            'negative_pct': negative_pct,
            'neutral_pct': neutral_pct,
            'total': total,
            'is_hostile': is_hostile,
            'message': 'Issue is hostile' if is_hostile else 'Sentiment is balanced'
        }
    
    # ============================================
    # KPI 3: DISTRICT CONCENTRATION INDEX
    # ============================================
    def get_district_concentration(self):
        """
        Formula: DistrictShare = MentionsDistrict / TotalVolume
        Returns top 3 districts with mention counts
        """
        tweet_query = self._get_tweet_query()
        news_query = self._get_news_query()
        
        # Chhattisgarh districts
        districts = [
            'Raipur', 'Bilaspur', 'Durg', 'Rajnandgaon', 'Korba', 'Raigarh',
            'Janjgir-Champa', 'Surguja', 'Bastar', 'Dantewada', 'Kanker',
            'Jagdalpur', 'Kondagaon', 'Narayanpur', 'Bijapur', 'Sukma'
        ]
        
        # Get total volume
        total_volume = Tweet.objects.filter(tweet_query).count() + \
                      NewsArticle.objects.filter(news_query).count()
        
        if total_volume == 0:
            return {
                'top_districts': [],
                'total_volume': 0,
                'message': 'No district data available'
            }
        
        district_data = []
        
        for district in districts:
            # Count mentions in tweets and news
            tweet_mentions = Tweet.objects.filter(
                tweet_query,
                text__icontains=district
            ).count()
            
            news_mentions = NewsArticle.objects.filter(
                news_query,
                Q(title__icontains=district) | Q(content__icontains=district)
            ).count()
            
            total_mentions = tweet_mentions + news_mentions
            
            if total_mentions > 0:
                share_pct = int((total_mentions / total_volume) * 100)
                district_data.append({
                    'district': district,
                    'mentions': total_mentions,
                    'share_pct': share_pct
                })
        
        # Sort by mentions and get top 3
        district_data.sort(key=lambda x: x['mentions'], reverse=True)
        top_3 = district_data[:3]
        
        message = f"Poverty discussion highest in {top_3[0]['district']}" if top_3 else "No district concentration found"
        
        return {
            'top_districts': top_3,
            'total_volume': total_volume,
            'message': message
        }
    
    # ============================================
    # KPI 4: ISSUE CLUSTER DETECTION
    # ============================================
    def get_issue_clusters(self):
        """
        Extract top 2-3 word phrases ranked by frequency
        Formula: ClusterScore = Frequency
        """
        tweet_query = self._get_tweet_query()
        news_query = self._get_news_query()
        
        tweets = Tweet.objects.filter(tweet_query)
        news = NewsArticle.objects.filter(news_query)
        
        # Extract 2-3 word phrases
        phrase_freq = Counter()
        
        for tweet in tweets:
            # Extract bigrams and trigrams
            words = re.findall(r'\b\w+\b', tweet.text.lower())
            for i in range(len(words) - 1):
                bigram = f"{words[i]} {words[i+1]}"
                if len(bigram) > 5:  # Filter very short phrases
                    phrase_freq[bigram] += 1
            for i in range(len(words) - 2):
                trigram = f"{words[i]} {words[i+1]} {words[i+2]}"
                if len(trigram) > 8:
                    phrase_freq[trigram] += 1
        
        for article in news:
            text = f"{article.title} {article.content}"
            words = re.findall(r'\b\w+\b', text.lower())
            for i in range(len(words) - 1):
                bigram = f"{words[i]} {words[i+1]}"
                if len(bigram) > 5:
                    phrase_freq[bigram] += 1
            for i in range(len(words) - 2):
                trigram = f"{words[i]} {words[i+1]} {words[i+2]}"
                if len(trigram) > 8:
                    phrase_freq[trigram] += 1
        
        # Filter out common stop phrases
        stop_phrases = ['of the', 'in the', 'to the', 'for the', 'on the']
        filtered_phrases = [(p, c) for p, c in phrase_freq.most_common(20) 
                           if p not in stop_phrases and not any(sw in p for sw in ['http', 'https', 'www'])]
        
        # Get top 3 clusters
        top_clusters = [
            {'phrase': phrase, 'frequency': count, 'score': count}
            for phrase, count in filtered_phrases[:3]
        ]
        
        message = "What exactly is the issue? " + (top_clusters[0]['phrase'] if top_clusters else "No clear clusters")
        
        return {
            'clusters': top_clusters,
            'total_phrases': len(filtered_phrases),
            'message': message
        }
    
    # ============================================
    # KPI 5: RISK TAG DETECTION
    # ============================================
    def get_risk_tags(self):
        """
        Predefined governance-sensitive keywords detection
        Formula: RiskCount = Number of posts containing sensitive keywords
        Keywords: protest, corruption, scam, hunger, death, negligence, hospital, violence
        """
        tweet_query = self._get_tweet_query()
        news_query = self._get_news_query()
        
        # Sensitive keywords
        risk_keywords = [
            'protest', 'corruption', 'scam', 'hunger', 'death', 
            'negligence', 'hospital', 'violence', 'fraud', 'bribe',
            'riot', 'crisis', 'emergency', 'failure'
        ]
        
        tweets = Tweet.objects.filter(tweet_query)
        news = NewsArticle.objects.filter(news_query)
        
        risk_count = 0
        keyword_breakdown = Counter()
        risky_items = []
        
        # Check tweets
        for tweet in tweets:
            text_lower = tweet.text.lower()
            found_risks = [kw for kw in risk_keywords if kw in text_lower]
            if found_risks:
                risk_count += 1
                keyword_breakdown.update(found_risks)
                risky_items.append({
                    'type': 'tweet',
                    'text': tweet.text[:100] + '...',
                    'keywords': found_risks
                })
        
        # Check news
        for article in news:
            text = f"{article.title} {article.content}".lower()
            found_risks = [kw for kw in risk_keywords if kw in text]
            if found_risks:
                risk_count += 1
                keyword_breakdown.update(found_risks)
                risky_items.append({
                    'type': 'news',
                    'text': article.title[:100] + '...',
                    'keywords': found_risks
                })
        
        # Determine alert level
        threshold_critical = 10
        threshold_high = 5
        threshold_medium = 2
        
        if risk_count >= threshold_critical:
            alert_status = 'CRITICAL'
            color = '#e74c3c'
        elif risk_count >= threshold_high:
            alert_status = 'HIGH'
            color = '#f39c12'
        elif risk_count >= threshold_medium:
            alert_status = 'MEDIUM'
            color = '#f9ca24'
        else:
            alert_status = 'LOW'
            color = '#27ae60'
        
        return {
            'risk_count': risk_count,
            'alert_status': alert_status,
            'color': color,
            'top_keywords': [{'keyword': kw, 'count': cnt} for kw, cnt in keyword_breakdown.most_common(5)],
            'risky_items': risky_items[:5],  # Top 5 risky items
            'message': f'{alert_status} risk detected with {risk_count} sensitive mentions'
        }
    
    # ============================================
    # KPI 6: ENGAGEMENT INTENSITY SCORE
    # ============================================
    def get_engagement_intensity(self):
        """
        Twitter only engagement metrics
        Formula: AvgEngagement = (TotalLikes + Retweets + Replies) / TotalTweets
        """
        tweet_query = self._get_tweet_query()
        tweets = Tweet.objects.filter(tweet_query)
        
        total_tweets = tweets.count()
        
        if total_tweets == 0:
            return {
                'avg_engagement': 0,
                'total_likes': 0,
                'total_retweets': 0,
                'total_replies': 0,
                'total_tweets': 0,
                'is_trending': False,
                'message': 'No tweet data available'
            }
        
        total_likes = sum(tweet.favorite_count for tweet in tweets)
        total_retweets = sum(tweet.retweet_count for tweet in tweets)
        total_replies = sum(tweet.reply_count for tweet in tweets)
        
        total_engagement = total_likes + total_retweets + total_replies
        avg_engagement = round(total_engagement / total_tweets, 2)
        
        # Check if gaining traction
        is_trending = avg_engagement > 10  # Threshold for "gaining traction"
        
        return {
            'avg_engagement': avg_engagement,
            'total_likes': total_likes,
            'total_retweets': total_retweets,
            'total_replies': total_replies,
            'total_tweets': total_tweets,
            'total_engagement': total_engagement,
            'is_trending': is_trending,
            'message': 'Issue is gaining traction!' if is_trending else 'Low engagement'
        }
    
    # ============================================
    # KPI 7: PUBLIC VS OFFICIAL GAP RATIO
    # ============================================
    def get_public_vs_official_gap(self):
        """
        Formula: GapRatio = PublicMentions / (PublicMentions + OfficialMentions)
        High gap = communication vacuum
        """
        tweet_query = self._get_tweet_query()
        tweets = Tweet.objects.filter(tweet_query)
        
        # Official account indicators
        official_indicators = ['cmo', 'gov', 'official', 'ministry', 'minister', 
                             'collector', 'district', 'dept', 'police']
        
        public_mentions = 0
        official_mentions = 0
        
        for tweet in tweets:
            username_lower = tweet.username.lower()
            
            # Check if official account
            is_official = any(indicator in username_lower for indicator in official_indicators)
            
            if is_official:
                official_mentions += 1
            else:
                public_mentions += 1
        
        total_mentions = public_mentions + official_mentions
        
        if total_mentions == 0:
            return {
                'public_mentions': 0,
                'official_mentions': 0,
                'gap_ratio': 0,
                'gap_percentage': 0,
                'status': 'NO DATA',
                'color': '#95a5a6',
                'message': 'No data to calculate gap'
            }
        
        gap_ratio = round(public_mentions / total_mentions, 2)
        gap_percentage = int(gap_ratio * 100)
        
        # Determine communication vacuum status
        if gap_percentage >= 90:
            status = 'CRITICAL'
            color = '#e74c3c'
            message = 'Severe communication vacuum - officials silent'
        elif gap_percentage >= 75:
            status = 'HIGH'
            color = '#f39c12'
            message = 'Communication gap detected'
        elif gap_percentage >= 60:
            status = 'MODERATE'
            color = '#f9ca24'
            message = 'Some official response present'
        else:
            status = 'BALANCED'
            color = '#27ae60'
            message = 'Good balance of public and official communication'
        
        return {
            'public_mentions': public_mentions,
            'official_mentions': official_mentions,
            'total_mentions': total_mentions,
            'gap_ratio': gap_ratio,
            'gap_percentage': gap_percentage,
            'status': status,
            'color': color,
            'message': message
        }
    
    # ============================================
    # COMPLETE DASHBOARD DATA
    # ============================================
    def get_complete_dashboard_data(self):
        """
        Get all 7 simplified KPIs for the dashboard
        """
        return {
            'keyword': self.keyword,
            'timestamp': self.now.isoformat(),
            'data_source': ('db_fallback' if self.using_fallback else 'realtime') if self.realtime_only else 'all_data',
            'total_volume': self.get_total_activity_volume(),
            'sentiment': self.get_sentiment_distribution(),
            'districts': self.get_district_concentration(),
            'clusters': self.get_issue_clusters(),
            'risk': self.get_risk_tags(),
            'engagement': self.get_engagement_intensity(),
            'gap': self.get_public_vs_official_gap()
        }


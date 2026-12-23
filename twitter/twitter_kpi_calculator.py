"""
Twitter KPI Calculator
Analyzes tweets and calculates engagement metrics
"""

from textblob import TextBlob
import pandas as pd
from collections import Counter
from datetime import datetime, timedelta
import re


class TwitterKPICalculator:
    """
    Calculates KPIs from Twitter data
    """
    
    def __init__(self, tweets):
        """
        Initialize with list of tweet dictionaries
        
        Args:
            tweets (list): List of tweet dicts with keys: text, retweet_count, favorite_count, etc.
        """
        self.tweets = tweets
        self.df = pd.DataFrame(tweets) if tweets else pd.DataFrame()
    
    def _analyze_sentiment(self, text):
        """Analyze sentiment using TextBlob"""
        if not text or not isinstance(text, str):
            return {'polarity': 0.0, 'sentiment': 'neutral'}
        
        blob = TextBlob(text)
        polarity = blob.sentiment.polarity
        
        if polarity > 0.1:
            sentiment = 'positive'
        elif polarity < -0.1:
            sentiment = 'negative'
        else:
            sentiment = 'neutral'
        
        return {
            'polarity': round(polarity, 3),
            'sentiment': sentiment
        }
    
    def positive_narrative_index(self):
        """Calculate positive narrative percentage"""
        if self.df.empty:
            return {'score': 0.0, 'positive_count': 0, 'total_count': 0}
        
        sentiments = [self._analyze_sentiment(row.get('text', ''))['sentiment'] 
                     for _, row in self.df.iterrows()]
        
        positive_count = sentiments.count('positive')
        total_count = len(sentiments)
        score = (positive_count / total_count * 100) if total_count > 0 else 0.0
        
        return {
            'score': round(score, 2),
            'positive_count': positive_count,
            'total_count': total_count,
            'percentage': f"{round(score, 1)}%"
        }
    
    def negative_narrative_index(self):
        """Calculate negative narrative percentage"""
        if self.df.empty:
            return {'score': 0.0, 'negative_count': 0, 'total_count': 0}
        
        sentiments = [self._analyze_sentiment(row.get('text', ''))['sentiment'] 
                     for _, row in self.df.iterrows()]
        
        negative_count = sentiments.count('negative')
        total_count = len(sentiments)
        score = (negative_count / total_count * 100) if total_count > 0 else 0.0
        
        return {
            'score': round(score, 2),
            'negative_count': negative_count,
            'total_count': total_count,
            'percentage': f"{round(score, 1)}%"
        }
    
    def engagement_score(self):
        """
        Calculate average engagement score
        Based on likes, retweets, replies, quotes
        """
        if self.df.empty:
            return {'score': 0.0, 'avg_engagement': 0.0}
        
        total_engagement = 0
        
        for _, row in self.df.iterrows():
            engagement = (
                int(row.get('favorite_count', 0)) +
                int(row.get('retweet_count', 0)) +
                int(row.get('reply_count', 0)) +
                int(row.get('quote_count', 0))
            )
            total_engagement += engagement
        
        avg_engagement = total_engagement / len(self.df) if len(self.df) > 0 else 0.0
        
        # Normalize to 0-100 scale (log scale for better distribution)
        import math
        score = min(math.log(avg_engagement + 1) * 10, 100) if avg_engagement > 0 else 0.0
        
        return {
            'score': round(score, 2),
            'avg_engagement': round(avg_engagement, 2),
            'total_engagement': total_engagement,
            'total_tweets': len(self.df)
        }
    
    def top_tweets(self, top_n=10):
        """
        Get top tweets by engagement
        
        Args:
            top_n (int): Number of top tweets to return
            
        Returns:
            list: Top tweets with engagement data
        """
        if self.df.empty:
            return []
        
        # Calculate total engagement for each tweet
        tweets_with_engagement = []
        
        for _, row in self.df.iterrows():
            engagement = (
                int(row.get('favorite_count', 0)) +
                int(row.get('retweet_count', 0)) +
                int(row.get('reply_count', 0)) +
                int(row.get('quote_count', 0))
            )
            
            sentiment = self._analyze_sentiment(row.get('text', ''))
            
            tweets_with_engagement.append({
                'tweet_id': row.get('tweet_id'),
                'text': row.get('text', '')[:200],  # Truncate for display
                'url': row.get('url', ''),
                'created_at': row.get('created_at', ''),
                'engagement': engagement,
                'retweets': int(row.get('retweet_count', 0)),
                'likes': int(row.get('favorite_count', 0)),
                'replies': int(row.get('reply_count', 0)),
                'sentiment': sentiment['sentiment'],
                'sentiment_score': sentiment['polarity']
            })
        
        # Sort by engagement
        tweets_with_engagement.sort(key=lambda x: x['engagement'], reverse=True)
        
        return tweets_with_engagement[:top_n]
    
    def extract_keywords(self, text, top_n=50):
        """Extract most common words from text"""
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been', 'has', 'have', 'had', 'will', 'would', 'could', 'should', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'rt', 'https', 'http', 'amp'}
        
        # Clean and tokenize
        words = re.findall(r'\b[a-z]{3,}\b', text.lower())
        words = [w for w in words if w not in stop_words]
        
        # Count frequencies
        word_counts = Counter(words)
        return word_counts.most_common(top_n)
    
    def top_emerging_issues(self, top_n=5):
        """Identify top issues from negative tweets"""
        if self.df.empty:
            return []
        
        all_text = ""
        
        for _, row in self.df.iterrows():
            text = row.get('text', '')
            sentiment = self._analyze_sentiment(text)
            
            if sentiment['sentiment'] == 'negative':
                all_text += " " + text
        
        top_keywords = self.extract_keywords(all_text, top_n)
        
        return [
            {'issue': keyword, 'mention_count': count}
            for keyword, count in top_keywords
        ]
    
    def tweet_frequency_analysis(self):
        """Analyze tweet posting frequency"""
        if self.df.empty or 'created_at' not in self.df.columns:
            return {
                'tweets_per_day': 0.0,
                'most_active_hour': None
            }
        
        # Parse dates
        dates = []
        hours = []
        
        for _, row in self.df.iterrows():
            try:
                created_at = row.get('created_at', '')
                if created_at:
                    # Twitter date format: "Wed Oct 10 20:19:24 +0000 2018"
                    dt = pd.to_datetime(created_at)
                    dates.append(dt.date())
                    hours.append(dt.hour)
            except:
                continue
        
        if not dates:
            return {
                'tweets_per_day': 0.0,
                'most_active_hour': None
            }
        
        # Calculate tweets per day
        unique_dates = set(dates)
        tweets_per_day = len(dates) / len(unique_dates) if unique_dates else 0.0
        
        # Find most active hour
        hour_counts = Counter(hours)
        most_active_hour = hour_counts.most_common(1)[0][0] if hour_counts else None
        
        return {
            'tweets_per_day': round(tweets_per_day, 2),
            'most_active_hour': most_active_hour,
            'total_days': len(unique_dates),
            'hour_distribution': dict(hour_counts)
        }
    
    def governance_risk_score(self):
        """Calculate governance risk based on Twitter sentiment"""
        if self.df.empty:
            return {'score': 0.0, 'risk_level': 'low'}
        
        negative_index = self.negative_narrative_index()
        
        # Calculate intensity of negative tweets
        negative_tweets = []
        for _, row in self.df.iterrows():
            text = row.get('text', '')
            sentiment = self._analyze_sentiment(text)
            if sentiment['sentiment'] == 'negative':
                negative_tweets.append(abs(sentiment['polarity']))
        
        avg_negative_intensity = sum(negative_tweets) / len(negative_tweets) if negative_tweets else 0.0
        
        # Risk score based on negative percentage and intensity
        risk_score = (
            negative_index['score'] * 0.6 +  # 60% weight on frequency
            avg_negative_intensity * 100 * 0.4  # 40% weight on intensity
        )
        
        # Determine risk level
        if risk_score >= 75:
            risk_level = 'critical'
        elif risk_score >= 50:
            risk_level = 'high'
        elif risk_score >= 25:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        return {
            'score': round(risk_score, 2),
            'risk_level': risk_level,
            'negative_percentage': negative_index['score'],
            'avg_negative_intensity': round(avg_negative_intensity, 3)
        }
    
    def get_all_kpis(self):
        """Get all KPIs in one call"""
        return {
            'positive_narrative_index': self.positive_narrative_index(),
            'negative_narrative_index': self.negative_narrative_index(),
            'engagement_score': self.engagement_score(),
            'top_tweets': self.top_tweets(10),
            'top_emerging_issues': self.top_emerging_issues(5),
            'tweet_frequency': self.tweet_frequency_analysis(),
            'governance_risk_score': self.governance_risk_score()
        }

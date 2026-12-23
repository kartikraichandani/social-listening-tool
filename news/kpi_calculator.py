"""
Sentiment Analysis & KPI Calculation Module
Uses TextBlob for sentiment analysis (No API keys required!)
"""

from textblob import TextBlob
import pandas as pd
from collections import Counter
from datetime import datetime, timedelta
import re


class SentimentAnalyzer:
    """
    Analyzes sentiment of text using TextBlob
    Returns polarity (-1 to 1) and subjectivity (0 to 1)
    """
    
    @staticmethod
    def analyze(text):
        """
        Analyze sentiment of text
        
        Args:
            text (str): Text to analyze
            
        Returns:
            dict: {
                'polarity': float (-1 to 1),
                'subjectivity': float (0 to 1),
                'sentiment': str ('positive', 'negative', 'neutral')
            }
        """
        if not text or not isinstance(text, str):
            return {
                'polarity': 0.0,
                'subjectivity': 0.0,
                'sentiment': 'neutral'
            }
        
        blob = TextBlob(text)
        polarity = blob.sentiment.polarity
        subjectivity = blob.sentiment.subjectivity
        
        # Classify sentiment
        if polarity > 0.1:
            sentiment = 'positive'
        elif polarity < -0.1:
            sentiment = 'negative'
        else:
            sentiment = 'neutral'
        
        return {
            'polarity': round(polarity, 3),
            'subjectivity': round(subjectivity, 3),
            'sentiment': sentiment
        }


class KPICalculator:
    """
    Calculates various KPIs from scraped articles
    """
    
    def __init__(self, articles):
        """
        Initialize with list of article dictionaries
        
        Args:
            articles (list): List of article dicts with keys: title, content, publish_date, etc.
        """
        self.articles = articles
        self.df = pd.DataFrame(articles) if articles else pd.DataFrame()
    
    def positive_narrative_index(self):
        """
        Calculate Positive Narrative Index
        Percentage of positive articles vs total articles
        
        Returns:
            dict: {
                'score': float (0-100),
                'positive_count': int,
                'total_count': int
            }
        """
        if self.df.empty:
            return {'score': 0.0, 'positive_count': 0, 'total_count': 0}
        
        # Analyze sentiment for each article
        sentiments = []
        for _, row in self.df.iterrows():
            text = f"{row.get('title', '')} {row.get('content', '')}"
            sentiment = SentimentAnalyzer.analyze(text)
            sentiments.append(sentiment['sentiment'])
        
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
        """
        Calculate Negative Narrative Index
        Percentage of negative articles vs total articles
        
        Returns:
            dict: {
                'score': float (0-100),
                'negative_count': int,
                'total_count': int
            }
        """
        if self.df.empty:
            return {'score': 0.0, 'negative_count': 0, 'total_count': 0}
        
        # Analyze sentiment for each article
        sentiments = []
        for _, row in self.df.iterrows():
            text = f"{row.get('title', '')} {row.get('content', '')}"
            sentiment = SentimentAnalyzer.analyze(text)
            sentiments.append(sentiment['sentiment'])
        
        negative_count = sentiments.count('negative')
        total_count = len(sentiments)
        score = (negative_count / total_count * 100) if total_count > 0 else 0.0
        
        return {
            'score': round(score, 2),
            'negative_count': negative_count,
            'total_count': total_count,
            'percentage': f"{round(score, 1)}%"
        }
    
    def issue_intensity_score(self):
        """
        Calculate Issue Intensity Score
        Based on negative sentiment intensity and frequency
        
        Returns:
            dict: {
                'score': float (0-100),
                'avg_negative_polarity': float,
                'negative_article_count': int
            }
        """
        if self.df.empty:
            return {'score': 0.0, 'avg_negative_polarity': 0.0, 'negative_article_count': 0}
        
        negative_polarities = []
        
        for _, row in self.df.iterrows():
            text = f"{row.get('title', '')} {row.get('content', '')}"
            sentiment = SentimentAnalyzer.analyze(text)
            
            if sentiment['sentiment'] == 'negative':
                negative_polarities.append(abs(sentiment['polarity']))
        
        avg_polarity = sum(negative_polarities) / len(negative_polarities) if negative_polarities else 0.0
        
        # Score based on both intensity and count
        count_factor = min(len(negative_polarities) / len(self.df) * 100, 50)
        intensity_factor = avg_polarity * 50
        score = count_factor + intensity_factor
        
        return {
            'score': round(min(score, 100), 2),
            'avg_negative_polarity': round(avg_polarity, 3),
            'negative_article_count': len(negative_polarities)
        }
    
    def issue_spike_alerts(self, threshold_hours=24):
        """
        Detect sudden spikes in negative articles
        
        Args:
            threshold_hours (int): Time window to check for spikes
            
        Returns:
            dict: {
                'spike_detected': bool,
                'recent_negative_count': int,
                'alert_level': str ('low', 'medium', 'high')
            }
        """
        if self.df.empty or 'publish_date' not in self.df.columns:
            return {
                'spike_detected': False,
                'recent_negative_count': 0,
                'alert_level': 'low'
            }
        
        # Filter recent articles
        now = datetime.now()
        threshold = now - timedelta(hours=threshold_hours)
        
        recent_negatives = 0
        
        for _, row in self.df.iterrows():
            try:
                if row.get('publish_date'):
                    pub_date = pd.to_datetime(row['publish_date'])
                    if pub_date >= threshold:
                        text = f"{row.get('title', '')} {row.get('content', '')}"
                        sentiment = SentimentAnalyzer.analyze(text)
                        if sentiment['sentiment'] == 'negative':
                            recent_negatives += 1
            except:
                continue
        
        # Determine alert level
        if recent_negatives >= 10:
            alert_level = 'high'
            spike_detected = True
        elif recent_negatives >= 5:
            alert_level = 'medium'
            spike_detected = True
        else:
            alert_level = 'low'
            spike_detected = False
        
        return {
            'spike_detected': spike_detected,
            'recent_negative_count': recent_negatives,
            'alert_level': alert_level,
            'time_window_hours': threshold_hours
        }
    
    def extract_keywords(self, text, top_n=50):
        """Extract most common words from text"""
        # Remove common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been', 'has', 'have', 'had', 'will', 'would', 'could', 'should', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'}
        
        # Clean and tokenize
        words = re.findall(r'\b[a-z]{3,}\b', text.lower())
        words = [w for w in words if w not in stop_words]
        
        # Count frequencies
        word_counts = Counter(words)
        return word_counts.most_common(top_n)
    
    def top_emerging_issues(self, top_n=5):
        """
        Identify top emerging issues based on negative articles
        
        Args:
            top_n (int): Number of top issues to return
            
        Returns:
            list: Top issues with counts
        """
        if self.df.empty:
            return []
        
        # Collect all negative article keywords
        all_text = ""
        
        for _, row in self.df.iterrows():
            text = f"{row.get('title', '')} {row.get('content', '')}"
            sentiment = SentimentAnalyzer.analyze(text)
            
            if sentiment['sentiment'] == 'negative':
                all_text += " " + text
        
        # Extract top keywords
        top_keywords = self.extract_keywords(all_text, top_n)
        
        return [
            {'issue': keyword, 'mention_count': count}
            for keyword, count in top_keywords
        ]
    
    def share_of_voice(self):
        """
        Calculate share of voice by issue/topic
        
        Returns:
            dict: Issues and their percentage of total articles
        """
        if self.df.empty or 'search_query' not in self.df.columns:
            return {}
        
        # Count articles per search query (issue)
        query_counts = self.df['search_query'].value_counts()
        total = len(self.df)
        
        share = {}
        for query, count in query_counts.items():
            share[query] = {
                'count': int(count),
                'percentage': round(count / total * 100, 2)
            }
        
        return share
    
    def governance_risk_score(self):
        """
        Calculate overall governance risk score
        Based on multiple factors
        
        Returns:
            dict: {
                'score': float (0-100),
                'risk_level': str ('low', 'medium', 'high', 'critical')
            }
        """
        if self.df.empty:
            return {'score': 0.0, 'risk_level': 'low'}
        
        # Calculate component scores
        negative_index = self.negative_narrative_index()
        intensity = self.issue_intensity_score()
        spike_alerts = self.issue_spike_alerts()
        
        # Weighted risk score
        negative_weight = 0.4
        intensity_weight = 0.4
        spike_weight = 0.2
        
        spike_score = {'low': 10, 'medium': 50, 'high': 100}.get(spike_alerts['alert_level'], 0)
        
        risk_score = (
            negative_index['score'] * negative_weight +
            intensity['score'] * intensity_weight +
            spike_score * spike_weight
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
            'components': {
                'negative_narrative': negative_index['score'],
                'issue_intensity': intensity['score'],
                'spike_alert': spike_alerts['alert_level']
            }
        }
    
    def get_all_kpis(self):
        """
        Get all KPIs in one call
        
        Returns:
            dict: All KPI data
        """
        return {
            'positive_narrative_index': self.positive_narrative_index(),
            'negative_narrative_index': self.negative_narrative_index(),
            'issue_intensity_score': self.issue_intensity_score(),
            'issue_spike_alerts': self.issue_spike_alerts(),
            'top_emerging_issues': self.top_emerging_issues(),
            'share_of_voice': self.share_of_voice(),
            'governance_risk_score': self.governance_risk_score()
        }

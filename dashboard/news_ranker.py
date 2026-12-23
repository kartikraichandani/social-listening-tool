"""
News Article Ranking System
Calculates reach score based on sentiment, relevance, and content depth
"""
from datetime import datetime, timedelta
from django.utils import timezone
import re
from textblob import TextBlob


class NewsRanker:
    """
    Ranks news articles by estimated reach using multiple factors:
    - Sentiment intensity (strong opinions = higher reach)
    - Keyword relevance (topic focus)
    - Article depth (content quality)
    - Recency (time decay)
    - Chhattisgarh relevance (must mention Chhattisgarh)
    """
    
    def __init__(self, articles, keyword='', chhattisgarh_only=True):
        """
        Initialize ranker with articles and search keyword
        
        Args:
            articles: QuerySet or list of NewsArticle objects
            keyword: Search keyword for relevance scoring
            chhattisgarh_only: Filter to only Chhattisgarh-related news
        """
        all_articles = list(articles)
        
        # Filter for Chhattisgarh-only articles
        if chhattisgarh_only:
            self.articles = self._filter_chhattisgarh_articles(all_articles)
        else:
            self.articles = all_articles
            
        self.keyword = keyword.lower()
    
    def _filter_chhattisgarh_articles(self, articles):
        """
        Filter articles to only include those mentioning Chhattisgarh
        
        Args:
            articles: List of NewsArticle objects
            
        Returns:
            list: Articles mentioning Chhattisgarh
        """
        chhattisgarh_keywords = [
            'chhattisgarh', 'chattisgarh', 'chhatisgarh',
            'raipur', 'bhilai', 'durg', 'bilaspur', 'korba',
            'raigarh', 'rajnandgaon', 'jagdalpur', 'bastar',
            'c.g.', 'c.g', 'cg state'
        ]
        
        filtered = []
        for article in articles:
            # Combine title and content for searching
            text = f"{article.title} {article.content}".lower()
            
            # Check if any Chhattisgarh keyword is present
            if any(keyword in text for keyword in chhattisgarh_keywords):
                filtered.append(article)
        
        return filtered
    
    def calculate_sentiment_score(self, article):
        """
        Calculate sentiment intensity score (0-40 points)
        Strong positive or negative sentiment = higher reach potential
        
        Returns:
            float: 0-40 based on sentiment extremity
        """
        try:
            # Analyze title and content
            text = f"{article.title} {article.content[:500]}"
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity  # -1 to +1
            
            # Convert to extremity score (distance from neutral)
            # Strong positive (+0.8) or strong negative (-0.8) both score high
            extremity = abs(polarity)
            
            # Scale to 0-40 points
            score = extremity * 40
            
            return min(40, score)
        except:
            return 0
    
    def calculate_relevance_score(self, article):
        """
        Calculate keyword relevance score (0-30 points)
        More keyword mentions = higher relevance
        
        Returns:
            float: 0-30 based on keyword density
        """
        if not self.keyword:
            return 15  # Neutral score if no keyword
        
        # Count keyword occurrences
        title_lower = article.title.lower()
        content_lower = article.content.lower()
        
        # Title mentions worth more (weight: 3x)
        title_count = title_lower.count(self.keyword) * 3
        
        # Content mentions
        content_count = content_lower.count(self.keyword)
        
        # Calculate density (mentions per 100 words)
        word_count = len(article.content.split())
        if word_count > 0:
            density = (title_count + content_count) / (word_count / 100)
        else:
            density = 0
        
        # Scale to 0-30 points (cap at 10 mentions)
        score = min(30, density * 3)
        
        return score
    
    def calculate_depth_score(self, article):
        """
        Calculate article depth score (0-20 points)
        Longer, more detailed articles = potential for higher reach
        
        Returns:
            float: 0-20 based on content length
        """
        content_length = len(article.content)
        
        # Score based on content length
        # 0-500 chars: 0-5 points
        # 500-1500 chars: 5-15 points
        # 1500+ chars: 15-20 points
        
        if content_length < 500:
            score = (content_length / 500) * 5
        elif content_length < 1500:
            score = 5 + ((content_length - 500) / 1000) * 10
        else:
            score = 15 + min(5, ((content_length - 1500) / 1000) * 2)
        
        return min(20, score)
    
    def calculate_recency_score(self, article):
        """
        Calculate recency score (0-10 points)
        Recent articles get a small boost
        
        Returns:
            float: 0-10 based on time since publication
        """
        try:
            # Use publish_date if available, otherwise scraped_at
            reference_date = article.publish_date or article.scraped_at
            
            if not reference_date:
                return 5  # Neutral score
            
            # Make reference_date timezone-aware if needed
            if timezone.is_naive(reference_date):
                reference_date = timezone.make_aware(reference_date)
            
            # Calculate age in days
            now = timezone.now()
            age_days = (now - reference_date).days
            
            # Scoring:
            # 0-1 day: 10 points
            # 1-7 days: 7-10 points
            # 7-30 days: 3-7 points
            # 30+ days: 0-3 points
            
            if age_days < 1:
                score = 10
            elif age_days < 7:
                score = 10 - (age_days * 0.5)
            elif age_days < 30:
                score = 7 - ((age_days - 7) * 0.17)
            else:
                score = max(0, 3 - ((age_days - 30) * 0.01))
            
            return max(0, min(10, score))
        except:
            return 5
    
    def calculate_reach_score(self, article):
        """
        Calculate total reach score (0-100 points)
        Combines all factors
        
        Returns:
            dict: {
                'article': article,
                'total_score': float,
                'sentiment_score': float,
                'relevance_score': float,
                'depth_score': float,
                'recency_score': float
            }
        """
        sentiment = self.calculate_sentiment_score(article)
        relevance = self.calculate_relevance_score(article)
        depth = self.calculate_depth_score(article)
        recency = self.calculate_recency_score(article)
        
        total = sentiment + relevance + depth + recency
        
        return {
            'article': article,
            'total_score': round(total, 2),
            'sentiment_score': round(sentiment, 2),
            'relevance_score': round(relevance, 2),
            'depth_score': round(depth, 2),
            'recency_score': round(recency, 2)
        }
    
    def get_ranked_articles(self, limit=10):
        """
        Get articles ranked by reach score
        
        Args:
            limit: Maximum number of articles to return
        
        Returns:
            list: Ranked articles with scores
        """
        # Calculate scores for all articles
        scored_articles = [
            self.calculate_reach_score(article) 
            for article in self.articles
        ]
        
        # Sort by total score descending
        scored_articles.sort(key=lambda x: x['total_score'], reverse=True)
        
        # Return top N
        return scored_articles[:limit]


def rank_news_articles(articles, keyword='', limit=10, chhattisgarh_only=True):
    """
    Convenience function to rank news articles
    
    Args:
        articles: QuerySet or list of NewsArticle objects
        keyword: Search keyword for relevance scoring
        limit: Maximum number of articles to return
        chhattisgarh_only: Filter to only Chhattisgarh-related news (default: True)
    
    Returns:
        list: Ranked articles with scores (Chhattisgarh-focused only)
    """
    ranker = NewsRanker(articles, keyword, chhattisgarh_only=chhattisgarh_only)
    return ranker.get_ranked_articles(limit)

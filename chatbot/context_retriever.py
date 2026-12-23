"""
Context Retriever - Fetches relevant data from database
Gets tweets, news articles, and KPIs for a specific keyword
"""
from django.db.models import Q
from news.models import NewsArticle
from twitter.models import Tweet
from news.kpi_calculator import KPICalculator
from twitter.twitter_kpi_calculator import TwitterKPICalculator
import logging

logger = logging.getLogger(__name__)


class ContextRetriever:
    """Retrieve and summarize context from database for chatbot"""
    
    def __init__(self, keyword):
        self.keyword = keyword
        
    def get_news_context(self, limit=10):
        """Get top news articles for keyword"""
        articles = NewsArticle.objects.filter(
            Q(keyword__icontains=self.keyword) | 
            Q(title__icontains=self.keyword) |
            Q(content__icontains=self.keyword)
        ).order_by('-scraped_at')[:limit]
        
        return [{
            'title': article.title,
            'content': article.content[:500],  # First 500 chars
            'url': article.url,
            'publish_date': article.publish_date,
            'authors': article.authors
        } for article in articles]
    
    def get_twitter_context(self, limit=20):
        """Get top tweets for keyword"""
        # Try to find tweets by username or content
        tweets = Tweet.objects.filter(
            Q(username__icontains=self.keyword) |
            Q(text__icontains=self.keyword)
        ).order_by('-retweet_count', '-favorite_count')[:limit]
        
        return [{
            'username': tweet.username,
            'text': tweet.text,
            'engagement': tweet.retweet_count + tweet.favorite_count,
            'created_at': tweet.created_at,
            'url': tweet.url
        } for tweet in tweets]
    
    def get_news_kpis(self):
        """Get KPI analysis for news articles"""
        articles = NewsArticle.objects.filter(keyword=self.keyword).values(
            'title', 'content', 'url', 'authors', 'publish_date'
        )
        
        if not articles:
            return None
        
        articles_list = list(articles)
        try:
            kpi_calc = KPICalculator(articles_list)
            kpis = kpi_calc.get_all_kpis()
            return {
                'positive_narrative': kpis.get('positive_narrative_index'),
                'negative_narrative': kpis.get('negative_narrative_index'),
                'issue_intensity': kpis.get('issue_intensity_score'),
                'governance_risk': kpis.get('governance_risk_score'),
                'sentiment_trend': kpis.get('sentiment_trend'),
                'top_keywords': kpis.get('top_emerging_issues', [])[:10]
            }
        except Exception as e:
            logger.error(f"Error calculating news KPIs: {e}")
            return None
    
    def get_twitter_kpis(self):
        """Get KPI analysis for tweets"""
        tweets = Tweet.objects.filter(
            Q(username__icontains=self.keyword) |
            Q(text__icontains=self.keyword)
        ).values(
            'username', 'text', 'retweet_count', 'favorite_count',
            'reply_count', 'quote_count', 'created_at', 'url'
        )
        
        if not tweets:
            return None
        
        tweets_list = list(tweets)
        try:
            kpi_calc = TwitterKPICalculator(tweets_list)
            kpis = kpi_calc.get_all_kpis()
            return {
                'engagement_score': kpis.get('engagement_score'),
                'sentiment': kpis.get('sentiment_distribution'),
                'governance_risk': kpis.get('governance_risk_score'),
                'top_tweets': kpis.get('top_tweets', [])[:5],
                'key_themes': kpis.get('top_emerging_issues', [])[:10]
            }
        except Exception as e:
            logger.error(f"Error calculating Twitter KPIs: {e}")
            return None
    
    def get_full_context(self):
        """Get complete context package for chatbot"""
        news_articles = self.get_news_context()
        tweets = self.get_twitter_context()
        news_kpis = self.get_news_kpis()
        twitter_kpis = self.get_twitter_kpis()
        
        context = {
            'keyword': self.keyword,
            'data_summary': {
                'news_count': len(news_articles),
                'tweet_count': len(tweets),
                'has_news_kpis': news_kpis is not None,
                'has_twitter_kpis': twitter_kpis is not None
            },
            'news': {
                'articles': news_articles,
                'kpis': news_kpis
            },
            'twitter': {
                'tweets': tweets,
                'kpis': twitter_kpis
            }
        }
        
        return context
    
    def format_context_for_llm(self):
        """Format context into a readable string for LLM"""
        context = self.get_full_context()
        
        formatted = f"# Context for keyword: {self.keyword}\n\n"
        
        # Summary
        formatted += f"## Data Available:\n"
        formatted += f"- News Articles: {context['data_summary']['news_count']}\n"
        formatted += f"- Tweets: {context['data_summary']['tweet_count']}\n\n"
        
        # News KPIs
        if context['news']['kpis']:
            kpis = context['news']['kpis']
            formatted += f"## News Sentiment Analysis:\n"
            
            # Handle dict values (KPIs return dicts with 'score' key)
            pos_score = kpis['positive_narrative'].get('score', 0) if isinstance(kpis['positive_narrative'], dict) else kpis['positive_narrative']
            neg_score = kpis['negative_narrative'].get('score', 0) if isinstance(kpis['negative_narrative'], dict) else kpis['negative_narrative']
            intensity = kpis['issue_intensity'].get('score', 0) if isinstance(kpis['issue_intensity'], dict) else kpis['issue_intensity']
            gov_risk = kpis['governance_risk'].get('score', 0) if isinstance(kpis['governance_risk'], dict) else kpis['governance_risk']
            
            formatted += f"- Positive Narrative: {pos_score:.2f}%\n"
            formatted += f"- Negative Narrative: {neg_score:.2f}%\n"
            formatted += f"- Issue Intensity: {intensity:.2f}\n"
            formatted += f"- Governance Risk Score: {gov_risk:.2f}\n"
            
            # Handle top keywords (could be list of dicts or strings)
            if kpis['top_keywords']:
                if isinstance(kpis['top_keywords'][0], dict):
                    keywords = [k.get('issue', '') for k in kpis['top_keywords'][:5]]
                else:
                    keywords = kpis['top_keywords'][:5]
                formatted += f"- Key Themes: {', '.join(str(k) for k in keywords)}\n\n"
            else:
                formatted += "\n"
        
        # Twitter KPIs
        if context['twitter']['kpis']:
            kpis = context['twitter']['kpis']
            formatted += f"## Twitter Sentiment Analysis:\n"
            
            # Handle dict values
            eng_score = kpis['engagement_score'].get('score', 0) if isinstance(kpis['engagement_score'], dict) else kpis['engagement_score']
            gov_risk = kpis['governance_risk'].get('score', 0) if isinstance(kpis['governance_risk'], dict) else kpis['governance_risk']
            
            formatted += f"- Engagement Score: {eng_score:.2f}\n"
            formatted += f"- Governance Risk: {gov_risk:.2f}\n"
            
            # Sentiment distribution
            if kpis.get('sentiment'):
                sentiment = kpis['sentiment']
                if isinstance(sentiment, dict):
                    pos_pct = sentiment.get('positive_percentage', 0)
                    neg_pct = sentiment.get('negative_percentage', 0)
                    formatted += f"- Positive: {pos_pct:.1f}%, Negative: {neg_pct:.1f}%\n"
            
            # Top themes
            if kpis.get('key_themes'):
                themes = kpis['key_themes'][:5]
                if themes:
                    if isinstance(themes[0], dict):
                        theme_names = [t.get('issue', '') for t in themes]
                    else:
                        theme_names = themes
                    formatted += f"- Key Themes: {', '.join(str(t) for t in theme_names)}\n"
            formatted += "\n"
        
        # Top News Headlines
        if context['news']['articles']:
            formatted += f"## Recent News Headlines:\n"
            for i, article in enumerate(context['news']['articles'][:5], 1):
                formatted += f"{i}. {article['title']}\n"
                formatted += f"   Summary: {article['content'][:200]}...\n\n"
        
        # Top Tweets
        if context['twitter']['tweets']:
            formatted += f"## Top Engaging Tweets:\n"
            for i, tweet in enumerate(context['twitter']['tweets'][:5], 1):
                formatted += f"{i}. @{tweet['username']}: {tweet['text'][:150]}...\n"
                formatted += f"   Engagement: {tweet['engagement']} (RT+Likes)\n\n"
        
        return formatted, context

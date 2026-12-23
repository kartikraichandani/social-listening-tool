"""
Analytics helper functions for comprehensive dashboard KPIs
Includes Twitter, News, and Common analytics
"""

import re
from collections import defaultdict, Counter


# ===== TWITTER ANALYTICS (8) =====

def twitter_word_cloud(tweets):
    """Word frequency for word cloud"""
    words = []
    # Comprehensive stop words list - filter generic/common words
    stop_words = {
        # Basic English
        'the', 'is', 'in', 'at', 'to', 'for', 'of', 'and', 'a', 'an', 'on', 'by', 'with', 'from', 'as', 'this', 'that', 'it', 'we', 'you', 'they', 'are', 'has', 'have', 'will', 'be', 'been', 'was', 'were', 'or', 'but', 'not', 'can', 'all', 'if', 'so', 'than', 'then', 'than', 'else', 'also', 'more', 'most', 'only', 'very', 'just', 'there', 'their', 'would', 'should', 'could', 'what', 'when', 'where', 'which', 'who', 'whom', 'whose', 'why', 'how', 'about', 'after', 'before', 'during', 'below', 'above', 'between', 'into', 'through', 'over', 'under', 'out', 'up', 'down', 'off', 'again', 'once', 'here', 'these', 'those', 'both', 'each', 'few', 'other', 'some', 'such', 'own', 'same', 'too', 'any', 'may', 'must', 'shall', 'her', 'him', 'his', 'our', 'its', 'them',
        # Generic governance/location
        'india', 'state', 'states', 'chhattisgarh', 'district', 'districts', 'government', 'govt', 'minister', 'ministers', 'chief', 'department', 'police', 'court', 'courts', 'office', 'official', 'officials', 'raipur', 'bastar', 'surguja', 'durg', 'bilaspur', 'rajnandgaon', 'jagdalpur', 'bhilai', 'korba', 'dhamtari', 'mahasamund', 'janjgir', 'champa', 'ambikapur',
        # Common verbs/actions
         'said', 'says', 'told', 'said', 'held', 'held', 'taken', 'given', 'made', 'asked', 'called'
    }
    
    for tweet in tweets:
        # Extract words from tweet text
        text = re.sub(r'http\S+|@\S+|#\S+', '', tweet.text.lower())
        words.extend([w for w in re.findall(r'\b\w+\b', text) if len(w) > 3 and w not in stop_words])
    
    word_freq = Counter(words).most_common(50)
    return {
        'words': [{'text': word, 'value': count} for word, count in word_freq]
    }


def twitter_sentiment(tweets):
    """Sentiment distribution using simple keyword analysis"""
    positive = negative = neutral = 0
    positive_words = ['good', 'great', 'excellent', 'happy', 'best', 'amazing', 'wonderful', 'success', 'achievement', 'सफलता', 'अच्छा', 'खुशी']
    negative_words = ['bad', 'worst', 'terrible', 'angry', 'sad', 'poor', 'problem', 'issue', 'crisis', 'समस्या', 'बुरा', 'गुस्सा']
    
    for tweet in tweets:
        text_lower = tweet.text.lower()
        pos_score = sum(1 for word in positive_words if word in text_lower)
        neg_score = sum(1 for word in negative_words if word in text_lower)
        
        if pos_score > neg_score:
            positive += 1
        elif neg_score > pos_score:
            negative += 1
        else:
            neutral += 1
    
    return {
        'labels': ['😊 Positive', '😐 Neutral', '😟 Negative'],
        'data': [positive, neutral, negative],
        'colors': ['#48bb78', '#cbd5e0', '#f56565']
    }


def twitter_hashtags(tweets):
    """Extract and count hashtags"""
    hashtags = []
    for tweet in tweets:
        hashtags.extend(re.findall(r'#(\w+)', tweet.text))
    
    hashtag_counts = Counter(hashtags).most_common(10)
    return {
        'labels': [f"#{tag}" for tag, _ in hashtag_counts],
        'data': [count for _, count in hashtag_counts]
    }


def twitter_viral_scores(tweets):
    """Calculate viral potential scores"""
    viral_tweets = []
    for tweet in tweets:
        engagement = tweet.retweet_count + tweet.favorite_count
        if engagement > 0:
            viral_score = (tweet.retweet_count * 2 + tweet.favorite_count) / 10
            viral_tweets.append({
                'username': tweet.username,
                'score': round(viral_score, 2),
                'engagement': engagement
            })
    
    viral_tweets.sort(key=lambda x: x['score'], reverse=True)
    top_viral = viral_tweets[:10]
    
    return {
        'labels': [f"@{t['username']}" for t in top_viral],
        'data': [t['score'] for t in top_viral]
    }


def twitter_reply_rates(tweets):
    """Analyze reply engagement rates"""
    accounts = defaultdict(lambda: {'replies': 0, 'total': 0})
    
    for tweet in tweets:
        accounts[tweet.username]['replies'] += getattr(tweet, 'reply_count', 0)
        accounts[tweet.username]['total'] += 1
    
    reply_rates = []
    for account, data in accounts.items():
        if data['total'] > 0:
            rate = (data['replies'] / data['total']) * 100
            reply_rates.append((account, rate))
    
    reply_rates.sort(key=lambda x: x[1], reverse=True)
    top_10 = reply_rates[:10]
    
    return {
        'labels': [f"@{acc}" for acc, _ in top_10],
        'data': [round(rate, 1) for _, rate in top_10]
    }


def twitter_account_types(tweets):
    """Classify accounts by type"""
    govt = news = political = others = 0
    
    for tweet in tweets:
        username_lower = tweet.username.lower()
        if any(word in username_lower for word in ['govt', 'cmo', 'minister', 'police', 'admin']):
            govt += 1
        elif any(word in username_lower for word in ['news', 'tv', 'media', 'ibc', 'zee']):
            news += 1
        elif any(word in username_lower for word in ['inc', 'bjp', 'congress', 'party']):
            political += 1
        else:
            others += 1
    
    return {
        'labels': ['🏛️ Government', '📺 News Media', '🗳️ Political', '👥 Others'],
        'data': [govt, news, political, others],
        'colors': ['#667eea', '#ed8936', '#f56565', '#48bb78']
    }


def twitter_length_analysis(tweets):
    """Analyze tweet length distribution"""
    short = medium = long = 0
    
    for tweet in tweets:
        length = len(tweet.text)
        if length < 100:
            short += 1
        elif length < 200:
            medium += 1
        else:
            long += 1
    
    return {
        'labels': ['Short (<100)', 'Medium (100-200)', 'Long (200+)'],
        'data': [short, medium, long],
        'colors': ['#4299e1', '#48bb78', '#ed8936']
    }


def twitter_hourly_engagement(tweets):
    """Engagement rate by hour of day"""
    hourly_engagement = defaultdict(lambda: {'total': 0, 'count': 0})
    
    for tweet in tweets:
        if tweet.created_at:
            try:
                hour = tweet.created_at.hour if hasattr(tweet.created_at, 'hour') else 12
                engagement = tweet.retweet_count + tweet.favorite_count
                hourly_engagement[hour]['total'] += engagement
                hourly_engagement[hour]['count'] += 1
            except:
                pass
    
    hours = []
    for hour in range(24):
        if hourly_engagement[hour]['count'] > 0:
            avg = hourly_engagement[hour]['total'] / hourly_engagement[hour]['count']
            hours.append((hour, avg))
    
    hours.sort(key=lambda x: x[1], reverse=True)
    top_hours = hours[:12]
    
    return {
        'labels': [f"{h:02d}:00" for h, _ in top_hours],
        'data': [round(avg, 0) for _, avg in top_hours]
    }


# ===== NEWS ANALYTICS (8) =====

def news_word_cloud(news):
    """Word frequency for news word cloud"""
    words = []
    # Comprehensive stop words list - filter generic/common words
    stop_words = {
        # Basic English
        'the', 'is', 'in', 'at', 'to', 'for', 'of', 'and', 'a', 'an', 'on', 'by', 'with', 'from', 'as', 'this', 'that', 'it', 'we', 'you', 'they', 'are', 'has', 'have', 'will', 'be', 'been', 'was', 'were', 'or', 'but', 'not', 'can', 'all', 'if', 'so', 'than', 'then', 'than', 'else', 'also', 'more', 'most', 'only', 'very', 'just', 'there', 'their', 'would', 'should', 'could', 'what', 'when', 'where', 'which', 'who', 'whom', 'whose', 'why', 'how', 'about', 'after', 'before', 'during', 'below', 'above', 'between', 'into', 'through', 'over', 'under', 'out', 'up', 'down', 'off', 'again', 'once', 'here', 'these', 'those', 'both', 'each', 'few', 'other', 'some', 'such', 'own', 'same', 'too', 'any', 'may', 'must', 'shall', 'her', 'him', 'his', 'our', 'its', 'them',
        # Generic governance/location
        'india', 'state', 'states', 'chhattisgarh', 'district', 'districts', 'government', 'govt', 'minister', 'ministers', 'chief', 'department', 'police', 'court', 'courts', 'office', 'official', 'officials', 'raipur', 'bastar', 'surguja', 'durg', 'bilaspur', 'rajnandgaon', 'jagdalpur', 'bhilai', 'korba', 'dhamtari', 'mahasamund', 'janjgir', 'champa', 'ambikapur',
        # Common verbs/actions
        'said', 'says', 'told', 'held', 'taken', 'given', 'made', 'asked', 'called'
    }
    
    for article in news:
        text = (article.title + ' ' + article.content).lower()
        text = re.sub(r'http\S+', '', text)
        words.extend([w for w in re.findall(r'\b\w+\b', text) if len(w) > 4 and w not in stop_words])
    
    word_freq = Counter(words).most_common(50)
    return {
        'words': [{'text': word, 'value': count} for word, count in word_freq]
    }


def news_sentiment(news):
    """News sentiment distribution"""
    positive = negative = neutral = 0
    positive_words = ['success', 'achievement', 'growth', 'progress', 'improved', 'better', 'positive', 'win', 'victory', 'celebration']
    negative_words = ['crisis', 'problem', 'concern', 'issue', 'protest', 'accident', 'death', 'hurt', 'delay', 'cancel']
    
    for article in news:
        text_lower = (article.title + ' ' + article.content[:500]).lower()
        pos_score = sum(1 for word in positive_words if word in text_lower)
        neg_score = sum(1 for word in negative_words if word in text_lower)
        
        if pos_score > neg_score:
            positive += 1
        elif neg_score > pos_score:
            negative += 1
        else:
            neutral += 1
    
    return {
        'labels': ['😊 Positive', '😐 Neutral', '😟 Negative'],
        'data': [positive, neutral, negative],
        'colors': ['#48bb78', '#cbd5e0', '#f56565']
    }


def news_topics(news):
    """Identify top topics/categories"""
    topics = defaultdict(int)
    topic_keywords = {
        'Agriculture': ['farmer', 'crop', 'paddy', 'agriculture', 'किसान', 'फसल'],
        'Infrastructure': ['road', 'bridge', 'metro', 'railway', 'development', 'सड़क'],
        'Health': ['hospital', 'health', 'medical', 'doctor', 'स्वास्थ्य'],
        'Education': ['school', 'student', 'education', 'university', 'शिक्षा'],
        'Politics': ['minister', 'government', 'election', 'policy', 'minister', 'मंत्री'],
        'Economy': ['economic', 'business', 'industry', 'employment', 'investment']
    }
    
    for article in news:
        text_lower = (article.title + ' ' + article.content[:300]).lower()
        for topic, keywords in topic_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                topics[topic] += 1
    
    sorted_topics = sorted(topics.items(), key=lambda x: x[1], reverse=True)
    return {
        'labels': [topic for topic, _ in sorted_topics],
        'data': [count for _, count in sorted_topics]
    }


def news_source_quality(news):
    """Analyze source credibility distribution"""
    high = medium = low = 0
    high_quality_keywords = ['union', 'government', 'official', 'press release']
    
    for article in news:
        title_lower = article.title.lower()
        content_lower = article.content[:200].lower()
        
        # Simple quality assessment based on content depth and source
        if any(kw in title_lower or kw in content_lower for kw in high_quality_keywords):
            high += 1
        elif len(article.content) > 500:
            medium += 1
        else:
            low += 1
    
    return {
        'labels': ['High Quality', 'Medium Quality', 'Low Quality'],
        'data': [high, medium, low],
        'colors': ['#48bb78', '#ed8936', '#cbd5e0']
    }


def news_reach_distribution(news, rank_function):
    """Distribution of news reach scores"""
    very_high = high = medium = low = 0
    
    ranked_news = rank_function(news, keyword='', limit=100)
    
    for item in ranked_news:
        score = item['total_score']
        if score >= 0.8:
            very_high += 1
        elif score >= 0.6:
            high += 1
        elif score >= 0.4:
            medium += 1
        else:
            low += 1
    
    return {
        'labels': ['Very High', 'High', 'Medium', 'Low'],
        'data': [very_high, high, medium, low],
        'colors': ['#48bb78', '#4299e1', '#ed8936', '#cbd5e0']
    }


def news_content_depth(news):
    """Analyze content depth distribution"""
    depth_data = []
    
    for article in news:
        word_count = len(article.content.split())
        depth_data.append(word_count)
    
    if depth_data:
        avg_depth = sum(depth_data) / len(depth_data)
        max_depth = max(depth_data)
        short = sum(1 for d in depth_data if d < 100)
        medium = sum(1 for d in depth_data if 100 <= d < 300)
        long = sum(1 for d in depth_data if d >= 300)
        
        return {
            'avg_words': round(avg_depth, 0),
            'max_words': max_depth,
            'distribution': {
                'labels': ['Short (<100)', 'Medium (100-300)', 'Long (300+)'],
                'data': [short, medium, long]
            }
        }
    
    return {'avg_words': 0, 'max_words': 0, 'distribution': {'labels': [], 'data': []}}


def news_publication_timing(news):
    """When news is published (day distribution)"""
    day_counts = defaultdict(int)
    
    for article in news:
        if article.publish_date:
            try:
                if hasattr(article.publish_date, 'strftime'):
                    day_counts[article.publish_date.strftime('%Y-%m-%d')] += 1
                else:
                    day_counts[str(article.publish_date).split()[0]] += 1
            except:
                pass
    
    sorted_days = sorted(day_counts.items())
    return {
        'labels': [day for day, _ in sorted_days],
        'data': [count for _, count in sorted_days]
    }


def news_geographic_coverage(news):
    """Geographic distribution of news"""
    locations = defaultdict(int)
    location_keywords = {
        'Raipur': ['raipur'],
        'Bilaspur': ['bilaspur'],
        'Durg': ['durg', 'bhilai'],
        'Korba': ['korba'],
        'Bastar': ['bastar', 'jagdalpur'],
        'Rajnandgaon': ['rajnandgaon'],
        'Other Cities': []
    }
    
    for article in news:
        text_lower = (article.title + ' ' + article.content[:300]).lower()
        matched = False
        for location, keywords in location_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                locations[location] += 1
                matched = True
                break
        if not matched:
            locations['Other Cities'] += 1
    
    return {
        'labels': list(locations.keys()),
        'data': list(locations.values())
    }


# ===== COMMON ANALYTICS (3) =====

def common_sentiment_trends(tweets, news):
    """Overall sentiment trends across platforms"""
    dates = defaultdict(lambda: {'positive': 0, 'neutral': 0, 'negative': 0})
    
    positive_words = ['good', 'great', 'excellent', 'success', 'achievement']
    negative_words = ['bad', 'worst', 'terrible', 'crisis', 'problem']
    
    for tweet in tweets:
        if tweet.created_at:
            try:
                date_str = str(tweet.created_at).split()[0]
                text_lower = tweet.text.lower()
                
                pos = sum(1 for w in positive_words if w in text_lower)
                neg = sum(1 for w in negative_words if w in text_lower)
                
                if pos > neg:
                    dates[date_str]['positive'] += 1
                elif neg > pos:
                    dates[date_str]['negative'] += 1
                else:
                    dates[date_str]['neutral'] += 1
            except:
                pass
    
    sorted_dates = sorted(dates.items())
    return {
        'labels': [date for date, _ in sorted_dates],
        'positive': [data['positive'] for _, data in sorted_dates],
        'neutral': [data['neutral'] for _, data in sorted_dates],
        'negative': [data['negative'] for _, data in sorted_dates]
    }


def common_content_volume(tweets, news):
    """Content volume over time"""
    dates = defaultdict(lambda: {'tweets': 0, 'news': 0})
    
    for tweet in tweets:
        if tweet.created_at:
            try:
                date_str = str(tweet.created_at).split()[0]
                dates[date_str]['tweets'] += 1
            except:
                pass
    
    for article in news:
        if article.publish_date:
            try:
                date_str = str(article.publish_date).split()[0]
                dates[date_str]['news'] += 1
            except:
                pass
    
    sorted_dates = sorted(dates.items())
    return {
        'labels': [date for date, _ in sorted_dates],
        'tweets': [data['tweets'] for _, data in sorted_dates],
        'news': [data['news'] for _, data in sorted_dates]
    }


def common_cross_platform_topics(tweets, news):
    """Topics appearing across both platforms"""
    tweet_words = []
    news_words = []
    
    stop_words = {'the', 'is', 'in', 'at', 'to', 'for', 'of', 'and', 'a', 'an'}
    
    for tweet in tweets:
        text = re.sub(r'http\S+|@\S+|#\S+', '', tweet.text.lower())
        tweet_words.extend([w for w in re.findall(r'\b\w+\b', text) if len(w) > 4 and w not in stop_words])
    
    for article in news:
        text = (article.title + ' ' + article.content[:300]).lower()
        news_words.extend([w for w in re.findall(r'\b\w+\b', text) if len(w) > 4 and w not in stop_words])
    
    tweet_freq = Counter(tweet_words)
    news_freq = Counter(news_words)
    
    # Find common words
    common_words = set(tweet_freq.keys()) & set(news_freq.keys())
    common_topics = [(word, tweet_freq[word] + news_freq[word]) for word in common_words]
    common_topics.sort(key=lambda x: x[1], reverse=True)
    
    top_10 = common_topics[:10]
    return {
        'labels': [word.capitalize() for word, _ in top_10],
        'data': [count for _, count in top_10]
    }

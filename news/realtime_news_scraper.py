"""
Real-time Google News Scraper for Chhattisgarh
Fetches news articles based on keywords
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime
import time
from django.utils import timezone
from news.models import NewsArticle


class RealTimeNewsScraper:
    """
    Fetches real-time news for Chhattisgarh + keyword
    """
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def search_keyword_chhattisgarh(self, keyword, max_results=15):
        """
        Search Google News for keyword + Chhattisgarh using RSS feed
        
        Args:
            keyword (str): Search keyword (e.g., "poverty", "health")
            max_results (int): Number of articles to fetch (default: 15)
        
        Returns:
            list: List of news article dictionaries
        """
        # Combine keyword with Chhattisgarh for regional focus
        query = f"{keyword} Chhattisgarh"
        # Use Google News RSS feed - more stable than scraping HTML
        # URL encode the query
        import urllib.parse
        encoded_query = urllib.parse.quote(query)
        rss_url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en"
        
        try:
            print(f"🔍 Searching Google News for: {query}")
            print(f"📡 RSS URL: {rss_url}")
            
            response = requests.get(rss_url, headers=self.headers, timeout=30)
            
            if response.status_code != 200:
                print(f"❌ Error {response.status_code}")
                return []
            
            print(f"📄 Response length: {len(response.content)} bytes")
            
            # Parse as XML (RSS is XML, not HTML)
            soup = BeautifulSoup(response.content, 'xml')
            if soup is None or len(soup.find_all('item')) == 0:
                # Fallback to html.parser if xml parser not available
                soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find all item elements (RSS entries)
            items = soup.find_all('item')
            print(f"📰 Found {len(items)} RSS items")
            
            if len(items) == 0:
                # Try alternative tag names
                items = soup.find_all('entry')
                print(f"📰 Found {len(items)} Atom entries")
            
            news_list = []
            
            for item in items[:max_results]:
                try:
                    # Extract article data from RSS
                    title_elem = item.find('title')
                    link_elem = item.find('link')
                    source_elem = item.find('source')
                    pub_date_elem = item.find('pubdate')
                    
                    if not title_elem:
                        continue
                    
                    title_text = title_elem.get_text(strip=True)
                    
                    # Google News RSS often has "Title - Source" format
                    # Try to split source from title
                    if ' - ' in title_text:
                        parts = title_text.rsplit(' - ', 1)
                        title = parts[0]
                        extracted_source = parts[1] if len(parts) > 1 else "Unknown"
                    else:
                        title = title_text
                        extracted_source = "Unknown"
                    
                    # Get link - Google News RSS uses text content for URL
                    if link_elem:
                        # Try text content first (standard RSS)
                        link = link_elem.get_text(strip=True)
                        # If empty, try href attribute
                        if not link:
                            link = link_elem.get('href', '')
                        # If still empty, try next sibling or parent attributes
                        if not link:
                            print(f"⚠️ Empty link for: {title[:50]}")
                            continue
                    else:
                        print(f"⚠️ No link element for: {title[:50]}")
                        continue
                    
                    # Validate URL
                    if not link.startswith('http'):
                        print(f"⚠️ Invalid URL format: {link[:100]}")
                        continue
                    
                    print(f"🔗 Article URL: {link[:80]}...")
                    
                    # Use source from RSS if available, otherwise use extracted
                    if source_elem:
                        source = source_elem.get_text(strip=True)
                    else:
                        source = extracted_source
                    
                    pub_date = pub_date_elem.get_text(strip=True) if pub_date_elem else ''
                    
                    # Create article dict matching Django NewsArticle model
                    article_data = {
                        'title': title,
                        'url': link,
                        'source': source,  # For display in frontend
                        'keyword': keyword,  # Match model field
                        'content': title,  # Use title as content since RSS doesn't have full text
                        'publish_date': timezone.now(),  # Model uses publish_date not published_at
                        'scraped_at': timezone.now(),
                    }
                    
                    news_list.append(article_data)
                    print(f"✅ Parsed: {title[:50]}...")
                
                except Exception as e:
                    print(f"❌ Error parsing article: {str(e)}")
                    continue
            
            print(f"✅ Found {len(news_list)} news articles")
            return news_list
        
        except Exception as e:
            print(f"❌ Scraping Error: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def save_to_database(self, news_data):
        """
        Save news articles to Django database
        
        Args:
            news_data (list): List of news article dictionaries
        
        Returns:
            dict: Statistics about saved articles
        """
        saved_count = 0
        duplicate_count = 0
        
        for article_data in news_data:
            url = article_data.get('url')
            
            # Check if already exists
            if NewsArticle.objects.filter(url=url).exists():
                duplicate_count += 1
                continue
            
            # Create new article - only use fields that exist in model
            try:
                NewsArticle.objects.create(
                    keyword=article_data.get('keyword'),
                    title=article_data.get('title'),
                    content=article_data.get('content', article_data.get('title')),
                    url=url,
                    publish_date=article_data.get('publish_date'),
                    authors=article_data.get('source', 'Unknown')  # Store source in authors field
                )
                saved_count += 1
            except Exception as e:
                print(f"Error saving article: {str(e)}")
        
        return {
            'saved': saved_count,
            'duplicates': duplicate_count,
            'total': len(news_data)
        }
    
    def fetch_and_save(self, keyword, max_results=15):
        """
        Complete workflow: Fetch news and save to database
        
        Args:
            keyword (str): Search keyword
            max_results (int): Number of articles to fetch
        
        Returns:
            dict: Results with articles and save statistics
        """
        # Fetch news
        news = self.search_keyword_chhattisgarh(keyword, max_results)
        
        if not news:
            return {
                'success': False,
                'articles': [],
                'stats': {'saved': 0, 'duplicates': 0, 'total': 0}
            }
        
        # Save to database
        stats = self.save_to_database(news)
        
        return {
            'success': True,
            'articles': news,
            'stats': stats,
            'keyword': keyword
        }


# Convenience function for quick use
def fetch_realtime_news(keyword, max_results=15):
    """
    Quick function to fetch and save real-time news
    
    Args:
        keyword (str): Search keyword
        max_results (int): Number of articles to fetch
    
    Returns:
        dict: Results with articles and statistics
    """
    scraper = RealTimeNewsScraper()
    return scraper.fetch_and_save(keyword, max_results)

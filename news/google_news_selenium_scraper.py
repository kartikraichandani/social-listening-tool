"""
Google News Selenium Scraper
Scrapes news articles from Google News using Selenium and newspaper3k
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from newspaper import Article
import time
import urllib.parse
from datetime import datetime


class GoogleNewsSeleniumScraper:
    """
    Scrapes Google News articles for given search queries
    """
    
    def __init__(self, headless=True):
        self.headless = headless
        self.driver = None
        self.wait = None
        self.seen_urls = set()
        
    def _setup_driver(self):
        """Initialize Chrome driver with options"""
        chrome_options = Options()
        
        if self.headless:
            chrome_options.add_argument("--headless=new")
        
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--disable-notifications")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        # Selenium 4.6+ automatically manages drivers via selenium-manager
        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 20)
        
    def _close_popups(self):
        """Close any popups or overlays"""
        try:
            xpaths = [
                "//button[contains(text(),'Accept')]",
                "//button[contains(text(),'Agree')]",
                "//button[contains(text(),'I Agree')]",
                "//button[contains(text(),'Got it')]",
                "//button[contains(@aria-label,'Close')]",
                "//span[text()='×']",
            ]
            
            for xp in xpaths:
                for btn in self.driver.find_elements(By.XPATH, xp):
                    try:
                        btn.click()
                        time.sleep(0.2)
                    except:
                        pass
            
            # Remove overlay elements
            self.driver.execute_script("""
                document.querySelectorAll(
                    'div[role="dialog"], div[class*="modal"], div[class*="popup"], div[class*="overlay"]'
                ).forEach(e => e.remove());
                document.body.style.overflow = 'auto';
            """)
        except:
            pass
    
    def scrape_query(self, query, max_scrolls=12, max_articles=300):
        """
        Scrape Google News for a specific query
        
        Args:
            query (str): Search query
            max_scrolls (int): Number of times to scroll down
            max_articles (int): Maximum articles to scrape per query
            
        Returns:
            list: List of article dictionaries
        """
        print(f"\n[SCRAPING] Query: {query}")
        
        articles = []
        encoded_query = urllib.parse.quote(query)
        search_url = (
            f"https://news.google.com/search?q={encoded_query}"
            f"&hl=en-IN&gl=IN&ceid=IN:en"
        )
        
        self.driver.get(search_url)
        time.sleep(4)
        self._close_popups()
        
        # Wait for search results to load
        try:
            self.wait.until(
                EC.presence_of_element_located(
                    (By.XPATH, "//div[contains(@class,'m5k28')]")
                )
            )
        except:
            print(f"[WARNING] No results found for: {query}")
            return articles
        
        # Scroll to load more articles
        for i in range(max_scrolls):
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            print(f"[SCROLL] {i+1}/{max_scrolls}")
        
        # Collect article links
        links = self.driver.find_elements(
            By.XPATH, "//div[contains(@class,'m5k28')]//a[contains(@href,'/read/')]"
        )
        
        urls = []
        for link in links:
            href = link.get_attribute("href")
            if href and href not in urls:
                urls.append(href)
        
        urls = urls[:max_articles]
        print(f"[FOUND] {len(urls)} article links")
        
        main_window = self.driver.current_window_handle
        
        # Scrape each article
        for idx, url in enumerate(urls, 1):
            if url in self.seen_urls:
                continue
            
            self.seen_urls.add(url)
            
            try:
                print(f"[{idx}/{len(urls)}] Scraping: {url[:80]}...")
                
                # Open article in new tab
                self.driver.execute_script("window.open(arguments[0]);", url)
                self.driver.switch_to.window(self.driver.window_handles[-1])
                time.sleep(3)
                self._close_popups()
                
                # Parse article using newspaper3k
                html = self.driver.page_source
                article = Article(url)
                article.download(input_html=html)
                article.parse()
                
                # Skip if no content
                if not article.text.strip():
                    print(f"[SKIP] No content found")
                    self.driver.close()
                    self.driver.switch_to.window(main_window)
                    continue
                
                # Store article data
                article_data = {
                    "search_query": query,
                    "title": article.title,
                    "authors": article.authors,
                    "publish_date": str(article.publish_date) if article.publish_date else None,
                    "content": article.text[:30000],  # Limit content size
                    "url": url,
                    "scraped_at": datetime.now().isoformat()
                }
                
                articles.append(article_data)
                print(f"[SUCCESS] {article.title[:60]}...")
                
                # Close tab and return to main window
                self.driver.close()
                self.driver.switch_to.window(main_window)
                time.sleep(1)
                
            except Exception as e:
                print(f"[ERROR] {str(e)[:100]}")
                # Ensure we return to main window
                try:
                    self.driver.switch_to.window(main_window)
                except:
                    pass
        
        return articles
    
    def scrape_multiple_queries(self, queries, max_scrolls=12, max_articles_per_query=300):
        """
        Scrape multiple search queries
        
        Args:
            queries (list): List of search query strings
            max_scrolls (int): Number of scrolls per query
            max_articles_per_query (int): Max articles per query
            
        Returns:
            list: Combined list of all articles
        """
        if not self.driver:
            self._setup_driver()
        
        all_articles = []
        
        for query in queries:
            articles = self.scrape_query(query, max_scrolls, max_articles_per_query)
            all_articles.extend(articles)
        
        return all_articles
    
    def close(self):
        """Close the browser"""
        if self.driver:
            self.driver.quit()
            self.driver = None
    
    def __enter__(self):
        """Context manager entry"""
        self._setup_driver()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()


# Convenience function
def scrape_google_news(query, max_articles=100):
    """
    Simple function to scrape Google News for a single query
    
    Args:
        query (str): Search query
        max_articles (int): Maximum articles to scrape
        
    Returns:
        list: List of article dictionaries
    """
    with GoogleNewsSeleniumScraper(headless=True) as scraper:
        articles = scraper.scrape_query(query, max_scrolls=10, max_articles=max_articles)
    
    return articles

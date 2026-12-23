"""
Twitter/X Profile Scraper using Selenium CDP
Captures tweets by monitoring network requests
"""

import json
import time
import base64
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import WebDriverException
from datetime import datetime


class TwitterSeleniumScraper:
    """
    Scrapes Twitter/X profiles using Chrome DevTools Protocol
    Requires Chrome to be running with remote debugging enabled
    """
    
    def __init__(self, debugger_address="127.0.0.1:9222"):
        """
        Initialize scraper
        
        Args:
            debugger_address (str): Chrome remote debugging address
        """
        self.debugger_address = debugger_address
        self.driver = None
    
    def _setup_driver(self):
        """Initialize Chrome driver with CDP logging"""
        opts = Options()
        opts.add_experimental_option("debuggerAddress", self.debugger_address)
        opts.set_capability("goog:loggingPrefs", {"performance": "ALL"})
        
        try:
            self.driver = webdriver.Chrome(options=opts)
            return True
        except WebDriverException as e:
            print(f"[ERROR] Cannot connect to Chrome. Make sure Chrome is running with:")
            print(f'        chrome.exe --remote-debugging-port=9222 --user-data-dir="C:\\chrome-debug"')
            raise
    
    def scrape_profile(self, username, scroll_pause=4, max_same_height=3):
        """
        Scrape all tweets from a Twitter profile
        
        Args:
            username (str): Twitter username (without @)
            scroll_pause (int): Seconds to wait between scrolls
            max_same_height (int): Times to retry when scroll height doesn't change
            
        Returns:
            list: List of tweet dictionaries
        """
        if not self.driver:
            self._setup_driver()
        
        print(f"\n[SCRAPING] Twitter profile: @{username}")
        
        # Navigate to profile
        self.driver.get(f"https://x.com/{username}")
        time.sleep(8)
        
        print("[SCROLLING] Loading tweets...")
        
        # Scroll to load all tweets
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        same_height_count = 0
        scroll_count = 0
        
        while True:
            # Scroll down
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(scroll_pause)
            scroll_count += 1
            
            # Check if we've reached the bottom
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            
            if new_height == last_height:
                same_height_count += 1
                print(f"[SCROLL {scroll_count}] Height unchanged ({same_height_count}/{max_same_height})")
            else:
                same_height_count = 0
                print(f"[SCROLL {scroll_count}] New content loaded")
            
            if same_height_count >= max_same_height:
                print("🛑 Reached end of available tweets")
                break
            
            last_height = new_height
        
        # Capture network responses
        print("[EXTRACTING] Capturing tweet data from network logs...")
        timelines = self._extract_tweets_from_logs()
        
        if not timelines:
            print("❌ No tweets captured")
            return []
        
        # Parse tweets from timeline responses
        all_tweets = self._parse_timelines(timelines, username)
        
        print(f"✅ Captured {len(all_tweets)} tweets from @{username}")
        return all_tweets
    
    def _extract_tweets_from_logs(self):
        """Extract UserTweets responses from browser network logs"""
        logs = self.driver.get_log("performance")
        timelines = []
        
        for entry in logs:
            msg = json.loads(entry["message"])["message"]
            
            # Only process network responses
            if msg.get("method") != "Network.responseReceived":
                continue
            
            response = msg.get("params", {}).get("response", {})
            url = response.get("url", "")
            
            # Only capture UserTweets API calls
            if "UserTweets" not in url:
                continue
            
            request_id = msg["params"]["requestId"]
            
            try:
                # Get response body
                body = self.driver.execute_cdp_cmd(
                    "Network.getResponseBody",
                    {"requestId": request_id}
                )
                
                raw = body.get("body", "")
                if not raw:
                    continue
                
                # Decode if base64 encoded
                if body.get("base64Encoded"):
                    raw = base64.b64decode(raw).decode("utf-8", errors="ignore")
                
                timeline_data = json.loads(raw)
                timelines.append(timeline_data)
                
            except Exception as e:
                # Skip failed requests
                continue
        
        return timelines
    
    def _parse_timelines(self, timelines, username):
        """
        Parse tweets from timeline API responses
        
        Args:
            timelines (list): List of timeline API response objects
            username (str): Twitter username
            
        Returns:
            list: Parsed tweet dictionaries
        """
        all_tweets = []
        seen_ids = set()
        
        for timeline in timelines:
            try:
                # Navigate through Twitter API response structure
                instructions = timeline.get("data", {}).get("user", {}).get("result", {}).get("timeline_v2", {}).get("timeline", {}).get("instructions", [])
                
                for instruction in instructions:
                    if instruction.get("type") != "TimelineAddEntries":
                        continue
                    
                    entries = instruction.get("entries", [])
                    
                    for entry in entries:
                        # Skip non-tweet entries
                        if not entry.get("entryId", "").startswith("tweet-"):
                            continue
                        
                        try:
                            # Extract tweet data
                            tweet_result = entry.get("content", {}).get("itemContent", {}).get("tweet_results", {}).get("result", {})
                            
                            if not tweet_result or "legacy" not in tweet_result:
                                continue
                            
                            legacy = tweet_result["legacy"]
                            tweet_id = legacy.get("id_str")
                            
                            # Skip duplicates
                            if tweet_id in seen_ids:
                                continue
                            
                            seen_ids.add(tweet_id)
                            
                            # Parse tweet data
                            tweet_data = {
                                "tweet_id": tweet_id,
                                "username": username,
                                "text": legacy.get("full_text", ""),
                                "created_at": legacy.get("created_at", ""),
                                "retweet_count": legacy.get("retweet_count", 0),
                                "favorite_count": legacy.get("favorite_count", 0),
                                "reply_count": legacy.get("reply_count", 0),
                                "quote_count": legacy.get("quote_count", 0),
                                "view_count": tweet_result.get("views", {}).get("count", "0"),
                                "url": f"https://x.com/{username}/status/{tweet_id}",
                                "scraped_at": datetime.now().isoformat()
                            }
                            
                            all_tweets.append(tweet_data)
                            
                        except Exception as e:
                            # Skip malformed tweets
                            continue
                
            except Exception as e:
                # Skip malformed timeline responses
                continue
        
        return all_tweets
    
    def save_raw_json(self, timelines, filename):
        """Save raw timeline data to JSON file"""
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(timelines, f, indent=2, ensure_ascii=False)
        print(f"✅ Saved raw data to {filename}")
    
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
def scrape_twitter_profile(username, scroll_pause=4):
    """
    Simple function to scrape a Twitter profile
    
    Args:
        username (str): Twitter username (without @)
        scroll_pause (int): Seconds between scrolls
        
    Returns:
        list: List of tweet dictionaries
        
    Note:
        Requires Chrome running with remote debugging:
        chrome.exe --remote-debugging-port=9222 --user-data-dir="C:\\chrome-debug"
    """
    with TwitterSeleniumScraper() as scraper:
        tweets = scraper.scrape_profile(username, scroll_pause=scroll_pause)
    
    return tweets

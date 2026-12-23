"""
Web Searcher - Search the web for Chhattisgarh-specific information
Uses DuckDuckGo (no API key needed) + Chhattisgarh geographic filtering
"""
import requests
from bs4 import BeautifulSoup
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class WebSearcher:
    """Search web for Chhattisgarh-specific context"""
    
    def __init__(self, keyword):
        self.keyword = keyword
        self.chhattisgarh_terms = [
            "Chhattisgarh", "CG", "Raipur", "Bastar", "Durg", "Bilaspur",
            "Jagdalpur", "Korba", "Rajnandgaon", "Chhattisgarh government"
        ]
    
    def search_duckduckgo(self, query, max_results=5):
        """Search DuckDuckGo for Chhattisgarh-specific information"""
        try:
            # Use query with Chhattisgarh context
            search_query = query
            
            # DuckDuckGo HTML search
            url = "https://html.duckduckgo.com/html/"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            params = {
                'q': search_query
            }
            
            response = requests.post(url, data=params, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            results = []
            
            # Parse search results
            for result in soup.find_all('div', class_='result')[:max_results]:
                try:
                    title_elem = result.find('a', class_='result__a')
                    snippet_elem = result.find('a', class_='result__snippet')
                    
                    if title_elem:
                        title = title_elem.get_text(strip=True)
                        url = title_elem.get('href', '')
                        snippet = snippet_elem.get_text(strip=True) if snippet_elem else ''
                        
                        results.append({
                            'title': title,
                            'url': url,
                            'snippet': snippet
                        })
                except Exception as e:
                    logger.warning(f"Error parsing search result: {e}")
                    continue
            
            return results
        
        except Exception as e:
            logger.error(f"DuckDuckGo search error: {e}")
            return []
    
    def search_google_programmable(self, query, max_results=5):
        """
        Alternative: Google Programmable Search Engine (requires API key)
        Free tier: 100 queries/day
        Setup: https://programmablesearchengine.google.com/
        """
        # TODO: Implement if user wants Google search instead
        # Requires GOOGLE_API_KEY and SEARCH_ENGINE_ID in settings
        pass
    
    def format_web_results(self, results):
        """Format web search results for LLM context"""
        if not results:
            return "No web results found for this query about Chhattisgarh. I cannot provide an answer without web sources."
        
        formatted = "## Web Search Results (Chhattisgarh-specific):\n\n"
        for i, result in enumerate(results, 1):
            formatted += f"{i}. **{result['title']}**\n"
            formatted += f"   {result['snippet']}\n"
            formatted += f"   Source: {result['url']}\n\n"
        
        return formatted
    
    def search_for_answer(self, question, max_results=8):
        """
        Search web for Chhattisgarh-specific information about the question
        Returns formatted string for LLM and raw results
        """
        # Automatically add Chhattisgarh context to search
        chhattisgarh_question = f"{question} Chhattisgarh"
        results = self.search_duckduckgo(chhattisgarh_question, max_results=max_results)
        
        return self.format_web_results(results), results
    
    def get_chhattisgarh_context(self):
        """
        Get Chhattisgarh-specific web context for the keyword
        Returns formatted string for LLM
        """
        query = f"{self.keyword} issue problem cause Chhattisgarh"
        results = self.search_duckduckgo(query, max_results=5)
        
        return self.format_web_results(results), results

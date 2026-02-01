"""
Tools that the AI agent can use to interact with the world
Each tool is a discrete capability (search, read, analyze)
"""
import requests
from typing import List, Dict, Any
from tavily import TavilyClient
from bs4 import BeautifulSoup
import time
from src.config import TAVILY_API_KEY, MAX_SEARCH_RESULTS

class ResearchTools:
    """
    Collection of tools the agent can use
    Why classes: Encapsulation, state management, easier testing
    """
    
    def __init__(self):
        # Initialize Tavily client for web search
        # Tavily is purpose-built for AI agents (clean results, no ads)
        self.tavily = TavilyClient(api_key=TAVILY_API_KEY)
        self.search_history = []  # Track what we've searched
        
    def web_search(self, query: str, num_results: int = MAX_SEARCH_RESULTS) -> List[Dict[str, Any]]:
        """
        Search the web and return structured results
        
        Args:
            query: Search query string
            num_results: Number of results to return
            
        Returns:
            List of dicts with 'title', 'url', 'content', 'score'
            
        Why Tavily over alternatives:
        - Optimized for AI (returns clean, relevant content)
        - Includes relevance scores
        - Handles rate limiting gracefully
        - Free tier is generous (1000/month)
        """
        try:
            print(f"🔍 Searching: {query}")
            
            # Tavily search with advanced depth for better results
            response = self.tavily.search(
                query=query,
                max_results=num_results,
                search_depth="advanced",  # More thorough search
                include_raw_content=True  # Get full page content
            )
            
            # Log search for memory/analysis
            self.search_history.append({
                "query": query,
                "timestamp": time.time(),
                "num_results": len(response.get("results", []))
            })
            
            # Extract and structure results
            results = []
            for item in response.get("results", []):
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "content": item.get("content", ""),
                    "score": item.get("score", 0.0),
                    "raw_content": item.get("raw_content", "")[:5000]  # Limit size
                })
            
            return results
            
        except Exception as e:
            print(f"❌ Search error: {str(e)}")
            return []
    
    def fetch_webpage(self, url: str) -> Dict[str, str]:
        """
        Fetch and parse a webpage's content
        
        Args:
            url: URL to fetch
            
        Returns:
            Dict with 'url', 'title', 'text', 'status'
            
        Why we need this:
        - Tavily gives snippets; sometimes we need full content
        - Direct source access for verification
        - Handle different content types
        """
        try:
            print(f"📄 Fetching: {url}")
            
            # Set timeout and user agent to avoid blocks
            headers = {
                "User-Agent": "ResearchMind AI Agent (Educational Project)"
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer"]):
                script.decompose()
            
            # Extract text
            text = soup.get_text(separator='\n', strip=True)
            title = soup.title.string if soup.title else "No title"
            
            return {
                "url": url,
                "title": title,
                "text": text[:10000],  # Limit to 10k chars
                "status": "success"
            }
            
        except Exception as e:
            print(f"❌ Fetch error for {url}: {str(e)}")
            return {
                "url": url,
                "title": "",
                "text": "",
                "status": f"error: {str(e)}"
            }
    
    def analyze_sources(self, sources: List[Dict]) -> Dict[str, Any]:
        """
        Analyze search results for quality and relevance
        
        Args:
            sources: List of search results
            
        Returns:
            Dict with analysis metrics
            
        Why this matters:
        - Not all sources are equal
        - Helps agent prioritize what to read deeply
        - Shows critical thinking in your project
        """
        if not sources:
            return {"quality_score": 0, "recommendation": "No sources found"}
        
        # Calculate aggregate metrics
        avg_score = sum(s.get("score", 0) for s in sources) / len(sources)
        
        # Check for authoritative domains
        authoritative_domains = [
            ".edu", ".gov", ".org", "arxiv.org", "github.com",
            "wikipedia.org", "nature.com", "science.org"
        ]
        
        authority_count = sum(
            1 for s in sources 
            if any(domain in s.get("url", "") for domain in authoritative_domains)
        )
        
        analysis = {
            "total_sources": len(sources),
            "avg_relevance_score": round(avg_score, 2),
            "authoritative_sources": authority_count,
            "quality_score": round((avg_score * 0.7 + (authority_count / len(sources)) * 0.3), 2),
            "recommendation": "Good quality sources" if avg_score > 0.7 else "Consider broader search"
        }
        
        return analysis
    
    def get_search_summary(self) -> str:
        """Return summary of all searches performed in this session"""
        if not self.search_history:
            return "No searches performed yet"
        
        total_searches = len(self.search_history)
        queries = [s["query"] for s in self.search_history]
        
        return f"Performed {total_searches} searches: {', '.join(queries[:5])}"

# Why this tool structure:
# 1. Single Responsibility: Each method does one thing well
# 2. Error Handling: Graceful degradation (return empty vs crash)
# 3. Logging: print statements help debug and demo
# 4. Documentation: Docstrings explain what/why for interviews
# 5. Metrics: Tracking shows data-driven decision making
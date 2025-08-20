"""
AutoGen tools for MRM Drill simulation.
Provides web search capabilities using SERPER API for AutoGen agents.
"""
import json
import logging
from typing import List, Dict, Any, Annotated, Callable
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


class SerperWebSearchTool:
    """SERPER web search tool for AutoGen agents."""
    
    def __init__(self):
        self.api_key = settings.serper_api_key
        self.base_url = "https://google.serper.dev/search"
    
    async def search_web(
        self,
        query: Annotated[str, "The search query to look up on the web"],
        num_results: Annotated[int, "Number of search results to return (default 3)"] = 3
    ) -> str:
        """
        Search the web using SERPER API and return formatted results with citations.
        
        Args:
            query: The search query
            num_results: Number of results to return (default 3)
            
        Returns:
            Formatted search results with citations
        """
        if not self.api_key:
            logger.warning("SERPER API key not configured")
            return "Web search is not available - SERPER API key not configured."
        
        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "q": query,
            "num": num_results
        }
        
        try:
            # Create client with SSL verification disabled to fix certificate issues
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.post(
                    self.base_url,
                    headers=headers,
                    json=payload,
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                
                # Format results with citations
                return self._format_search_results(data, query)
                
        except Exception as e:
            logger.error(f"SERPER search error: {e}")
            return f"Web search failed: {str(e)}"
    
    def _format_search_results(self, data: Dict[str, Any], query: str) -> str:
        """Format search results with proper markdown citations."""
        if not data or "organic" not in data:
            return f"*No current web search results found for: {query}*"
        
        formatted = f"### 🌐 Current Web Research\n\n"
        
        for i, item in enumerate(data["organic"][:3], 1):
            title = item.get("title", "No title")
            snippet = item.get("snippet", "No description available")
            link = item.get("link", "No link")
            
            # Extract domain for cleaner citation
            domain = link.split('/')[2] if '/' in link else link
            
            formatted += f"**{i}. [{title}]({link})**\n"
            formatted += f"{snippet}\n"
            formatted += f"*Source: {domain}*\n\n"
        
        formatted += "*Note: Above information reflects current regulatory guidance and industry practices.*\n"
        
        return formatted

    def get_tool_schema(self) -> Dict[str, Any]:
        """Get the tool schema for AutoGen registration."""
        return {
            "type": "function",
            "function": {
                "name": "search_web",
                "description": "Search the web for current information and return results with citations. Use this when you need up-to-date information about regulations, market conditions, or recent developments in model risk management.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The search query to look up on the web"
                        },
                        "num_results": {
                            "type": "integer",
                            "description": "Number of search results to return (default 3)",
                            "default": 3
                        }
                    },
                    "required": ["query"]
                }
            }
        }


# Global instance for reuse
serper_tool = SerperWebSearchTool()


def create_web_search_tool() -> Callable:
    """Create and return a configured web search tool for AutoGen agents."""
    # Return the function directly for AutoGen 0.7.2 compatibility
    return serper_tool.search_web

import httpx
from typing import List, Dict, Optional
import asyncio
from urllib.parse import quote
import json

from config import settings

class WebSearchAPI:
    def __init__(self):
        self.serpapi_key = settings.SERPAPI_API_KEY
        self.google_api_key = settings.GOOGLE_API_KEY
        self.google_cx = settings.GOOGLE_CX_ID
    
    async def search_serpapi(self, query: str, num_results: int = 5) -> List[Dict]:
        """Search using SerpAPI (Google results)"""
        if not self.serpapi_key:
            return []
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://serpapi.com/search",
                    params={
                        "q": query,
                        "api_key": self.serpapi_key,
                        "engine": "google",
                        "num": num_results
                    }
                )
                
                data = response.json()
                results = []
                
                for result in data.get("organic_results", []):
                    results.append({
                        'title': result.get('title'),
                        'content': result.get('snippet'),
                        'source': 'Google Search',
                        'source_url': result.get('link'),
                        'published_date': None,
                        'author': None
                    })
                
                return results
        except Exception as e:
            print(f"SerpAPI error: {e}")
            return []
    
    async def search_duckduckgo(self, query: str) -> List[Dict]:
        """Search using DuckDuckGo API (free)"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.duckduckgo.com/",
                    params={
                        "q": query,
                        "format": "json",
                        "no_html": 1,
                        "skip_disambig": 1
                    }
                )
                
                data = response.json()
                results = []
                
                # Abstract
                if data.get('Abstract'):
                    results.append({
                        'title': data.get('Heading', query),
                        'content': data.get('Abstract'),
                        'source': 'DuckDuckGo',
                        'source_url': data.get('AbstractURL'),
                        'published_date': None,
                        'author': None
                    })
                
                # Related topics
                for topic in data.get('RelatedTopics', [])[:4]:
                    if isinstance(topic, dict) and 'Text' in topic:
                        results.append({
                            'title': topic.get('Text', '').split('.')[0][:200],
                            'content': topic.get('Text'),
                            'source': 'DuckDuckGo',
                            'source_url': topic.get('FirstURL'),
                            'published_date': None,
                            'author': None
                        })
                
                return results
        except Exception as e:
            print(f"DuckDuckGo error: {e}")
            return []
    
    async def search_all(self, query: str) -> List[Dict]:
        """Search across all available web search APIs"""
        tasks = []
        
        if self.serpapi_key:
            tasks.append(self.search_serpapi(query))
        
        tasks.append(self.search_duckduckgo(query))
        
        results = await asyncio.gather(*tasks)
        
        # Flatten and deduplicate
        all_results = []
        seen_urls = set()
        
        for search_results in results:
            for result in search_results:
                if result.get('source_url') not in seen_urls:
                    seen_urls.add(result.get('source_url'))
                    all_results.append(result)
        
        return all_results[:10]  # Return top 10
# print(aiohttp)
import aiohttp
import asyncio
from urllib.parse import quote
from typing import Optional, Tuple, Dict, List
import re

class WikipediaCrawler:
    """Wikipedia content crawler - FULLY FIXED"""
    
    def __init__(self):
        self.headers = {
            "User-Agent": "Knowledge-System/1.0 (educational project)",
            "Accept": "application/json"
        }
    
    async def fetch_summary(self, query: str) -> Tuple[Optional[str], Optional[str]]:
        """Fetch page summary from Wikipedia"""
        print(f"🔍 Searching Wikipedia for: {query}")
        
        search_url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(search_url, params=params, headers=self.headers) as response:
                    if response.status != 200:
                        print(f"❌ HTTP Error {response.status}: {await response.text()}")
                        return None, None
                    
                    data = await response.json()
                    
                    if "error" in data:
                        print(f"❌ API Error: {data['error'].get('info', 'Unknown error')}")
                        return None, None
                    
                    if not data.get("query") or not data["query"]["search"]:
                        print("❌ No search results found")
                        return None, None
                    
                    page_title = data["query"]["search"][0]["title"]
                    print(f"📄 Found page: {page_title}")
                    
                    # Fetch summary
                    return await self.fetch_page_summary(page_title)
                    
        except aiohttp.ClientError as e:
            print(f"⚠️ Network error: {e}")
            return None, None
        except Exception as e:
            print(f"⚠️ Wikipedia fetch error: {e}")
            return None, None
    
    async def fetch_page_summary(self, page_title: str) -> Tuple[Optional[str], Optional[str]]:
        """Fetch summary for a specific page title"""
        encoded_title = quote(page_title)
        summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded_title}"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(summary_url, headers=self.headers) as response:
                    if response.status != 200:
                        print(f"❌ HTTP Error {response.status} for page summary")
                        return None, None
                    
                    data = await response.json()
                    
                    title = data.get("title", page_title)
                    extract = data.get("extract", "")
                    
                    if extract:
                        print(f"✅ Fetched summary for: {title}")
                        return title, extract
                    else:
                        print(f"❌ No content found for: {title}")
                        return None, None
                    
        except aiohttp.ClientError as e:
            print(f"⚠️ Network error fetching page summary: {e}")
            return None, None
        except Exception as e:
            print(f"⚠️ Wikipedia page fetch error: {e}")
            return None, None
    
    async def search(self, query: str, limit: int = 5) -> List[Dict]:
        """Search Wikipedia for articles"""
        search_url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": limit,
            "format": "json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(search_url, params=params, headers=self.headers) as response:
                    if response.status != 200:
                        print(f"❌ HTTP Error {response.status}")
                        return []
                    
                    data = await response.json()
                    
                    if "error" in data:
                        print(f"❌ API Error: {data['error'].get('info', 'Unknown')}")
                        return []
                    
                    results = []
                    for item in data.get("query", {}).get("search", []):
                        results.append({
                            "title": item.get("title"),
                            "pageid": item.get("pageid"),
                            "snippet": item.get("snippet"),
                            "wordcount": item.get("wordcount"),
                            "timestamp": item.get("timestamp")
                        })
                    
                    return results
        except aiohttp.ClientError as e:
            print(f"⚠️ Network error: {e}")
            return []
        except Exception as e:
            print(f"⚠️ Wikipedia search error: {e}")
            return []
    
    async def fetch_full_article(self, page_title: str) -> Optional[str]:
        """Fetch full article content"""
        encoded_title = quote(page_title)
        content_url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "parse",
            "page": page_title,
            "format": "json",
            "prop": "text"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(content_url, params=params, headers=self.headers) as response:
                    if response.status != 200:
                        print(f"❌ HTTP Error {response.status}")
                        return None
                    
                    data = await response.json()
                    
                    if "error" in data:
                        print(f"❌ API Error: {data['error'].get('info', 'Unknown')}")
                        return None
                    
                    if "parse" in data and "text" in data["parse"]:
                        html_content = data["parse"]["text"]["*"]
                        # Simple HTML tag removal
                        import re
                        text = re.sub('<[^<]+?>', '', html_content)
                        return text[:10000]
                    
                    return None
                    
        except aiohttp.ClientError as e:
            print(f"⚠️ Network error: {e}")
            return None
        except Exception as e:
            print(f"⚠️ Wikipedia article fetch error: {e}")
            return None


# Global instance
wikipedia_crawler = WikipediaCrawler()

# Compatibility function
async def fetch_from_web(query: str):
    """Async wrapper for WikipediaCrawler"""
    return await wikipedia_crawler.fetch_summary(query)
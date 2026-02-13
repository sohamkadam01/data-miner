import feedparser
import httpx
from bs4 import BeautifulSoup
from newspaper import Article
from datetime import datetime
from typing import List, Dict, Optional
import asyncio
from urllib.parse import urlparse

from config import settings

class RSSFeedCrawler:
    def __init__(self):
        self.feeds = settings.RSS_FEEDS
    
    async def fetch_feed(self, feed_url: str) -> List[Dict]:
        """Fetch and parse a single RSS feed"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(feed_url, timeout=30)
                feed = feedparser.parse(response.content)
                
                articles = []
                for entry in feed.entries[:10]:  # Limit per feed
                    article = await self._parse_entry(entry)
                    if article:
                        articles.append(article)
                
                return articles
        except Exception as e:
            print(f"Error fetching feed {feed_url}: {e}")
            return []
    
    async def _parse_entry(self, entry) -> Optional[Dict]:
        """Parse a single RSS entry"""
        try:
            # Extract main content
            content = ""
            if hasattr(entry, 'content'):
                content = entry.content[0].value
            elif hasattr(entry, 'summary'):
                content = entry.summary
            
            # Use newspaper3k for better article extraction
            article = Article(entry.link)
            article.download()
            article.parse()
            
            return {
                'title': entry.get('title', ''),
                'content': article.text[:5000] if article.text else content[:5000],
                'summary': article.summary[:500] if article.summary else entry.get('summary', '')[:500],
                'source': 'RSS',
                'source_url': entry.link,
                'author': entry.get('author', 'Unknown'),
                'published_date': datetime(*entry.published_parsed[:6]) if hasattr(entry, 'published_parsed') else datetime.now(),
                'tags': [tag.term for tag in entry.get('tags', [])] if hasattr(entry, 'tags') else []
            }
        except Exception as e:
            print(f"Error parsing entry: {e}")
            return None
    
    async def fetch_all_feeds(self) -> List[Dict]:
        """Fetch all RSS feeds concurrently"""
        tasks = [self.fetch_feed(feed) for feed in self.feeds]
        results = await asyncio.gather(*tasks)
        
        # Flatten results
        articles = []
        for feed_articles in results:
            articles.extend(feed_articles)
        
        return articles
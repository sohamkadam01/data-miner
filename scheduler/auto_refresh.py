# scheduler/auto_refresh.py - COMPLETE REWRITE - NO CELERY, NO SETTINGS DEPENDENCY

import asyncio
from datetime import datetime
from typing import List, Dict, Optional
import warnings

# Suppress warnings
warnings.filterwarnings("ignore")

# Try to import dependencies, but don't fail if they're not available
try:
    from crawler.rss_feeder import RSSFeedCrawler
    from crawler.web_search import WebSearchAPI
    from crawler.wikipedia import WikipediaCrawler
    from crawler.arxiv import ArxivCrawler
    from database.postgres import db_manager
    from vector_store.faiss_index import faiss_store
    from knowledge_graph.graph_builder import knowledge_graph
    CRAWLERS_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Some crawlers not available: {e}")
    CRAWLERS_AVAILABLE = False

class AutoRefreshScheduler:
    """Auto-refresh scheduler - NO CELERY, NO EXTERNAL DEPENDENCIES"""
    
    def __init__(self):
        self.enabled = False
        self.crawlers_available = CRAWLERS_AVAILABLE
        
        if self.crawlers_available:
            try:
                self.rss_crawler = RSSFeedCrawler()
                self.web_search = WebSearchAPI()
                self.wikipedia = WikipediaCrawler()
                self.arxiv = ArxivCrawler()
                print("✅ Auto-refresh scheduler initialized")
                self.enabled = True
            except Exception as e:
                print(f"⚠️ Failed to initialize crawlers: {e}")
                self.enabled = False
        else:
            print("📅 Auto-refresh scheduler disabled (crawlers not available)")
    
    async def refresh_all_sources(self) -> Dict:
        """Refresh all data sources - manual mode only"""
        if not self.enabled or not self.crawlers_available:
            return {
                "status": "disabled",
                "message": "Auto-refresh is disabled. Install required crawlers to enable."
            }
        
        print(f"\n🔄 [{datetime.now().strftime('%H:%M:%S')}] Starting manual refresh...")
        
        results = {}
        
        # Run each crawler individually with error handling
        try:
            rss_result = await self.refresh_rss_feeds()
            results['rss'] = rss_result
        except Exception as e:
            results['rss'] = f"Failed: {e}"
        
        try:
            wiki_result = await self.refresh_wikipedia_trending()
            results['wikipedia'] = wiki_result
        except Exception as e:
            results['wikipedia'] = f"Failed: {e}"
        
        try:
            arxiv_result = await self.refresh_arxiv_papers()
            results['arxiv'] = arxiv_result
        except Exception as e:
            results['arxiv'] = f"Failed: {e}"
        
        print(f"✅ [{datetime.now().strftime('%H:%M:%S')}] Manual refresh completed")
        
        return {
            "status": "completed",
            "timestamp": datetime.now().isoformat(),
            "results": results
        }
    
    async def refresh_rss_feeds(self) -> str:
        """Fetch latest RSS articles"""
        if not hasattr(self, 'rss_crawler'):
            return "RSS crawler not available"
        
        try:
            articles = await self.rss_crawler.fetch_all_feeds()
            
            if not articles:
                return "No articles found"
            
            count = 0
            with db_manager.get_session() as session:
                for article in articles[:5]:  # Limit to 5 for performance
                    try:
                        doc = db_manager.add_document(session, article)
                        faiss_store.add_documents([article])
                        
                        # Only add to knowledge graph if available
                        if hasattr(knowledge_graph, 'add_document_to_graph'):
                            knowledge_graph.add_document_to_graph(
                                doc.id,
                                article['title'],
                                article['content'],
                                article.get('tags', [])
                            )
                        count += 1
                    except Exception as e:
                        print(f"   ⚠️ Failed to add article: {e}")
            
            return f"Added {count} RSS articles"
        except Exception as e:
            return f"RSS refresh failed: {e}"
    
    async def refresh_wikipedia_trending(self) -> str:
        """Fetch trending Wikipedia articles"""
        if not hasattr(self, 'wikipedia'):
            return "Wikipedia crawler not available"
        
        trending_topics = [
            "Artificial intelligence", 
            "Machine learning",
            "Climate change", 
            "Space exploration", 
            "Genetics",
            "Quantum computing",
            "Renewable energy"
        ]
        
        count = 0
        for topic in trending_topics[:3]:  # Limit to 3 for performance
            try:
                title, content = await self.wikipedia.fetch_summary(topic)
                if content:
                    with db_manager.get_session() as session:
                        db_manager.add_document(session, {
                            'title': title,
                            'content': content,
                            'source': 'Wikipedia',
                            'source_url': f'https://en.wikipedia.org/wiki/{title.replace(" ", "_")}'
                        })
                        
                        faiss_store.add_documents([{
                            'title': title,
                            'content': content,
                            'source': 'Wikipedia'
                        }])
                        count += 1
            except Exception as e:
                print(f"   ⚠️ Failed to fetch {topic}: {e}")
        
        return f"Added {count} Wikipedia articles"
    
    async def refresh_arxiv_papers(self) -> str:
        """Fetch latest AI papers from arXiv"""
        if not hasattr(self, 'arxiv'):
            return "arXiv crawler not available"
        
        try:
            papers = await self.arxiv.search_papers("machine learning", max_results=3)
            
            count = 0
            with db_manager.get_session() as session:
                for paper in papers:
                    db_manager.add_document(session, paper)
                    faiss_store.add_documents([paper])
                    count += 1
            
            return f"Added {count} arXiv papers"
        except Exception as e:
            return f"arXiv refresh failed: {e}"

# Create a simple function for manual refresh (NO CELERY)
async def scheduled_refresh():
    """Manual refresh function - call this when you want to refresh"""
    scheduler = AutoRefreshScheduler()
    return await scheduler.refresh_all_sources()

# For backward compatibility with code that expects celery_app
class DummyCelery:
    def __init__(self):
        self.name = "dummy"
    def task(self, *args, **kwargs):
        def decorator(func):
            return func
        return decorator

# Dummy celery_app to prevent import errors
celery_app = DummyCelery()

__all__ = ['scheduled_refresh', 'AutoRefreshScheduler', 'celery_app']
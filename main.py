# main.py - HYBRID MODE - Works as both Web API AND Terminal App

from fastapi import FastAPI, HTTPException, Depends, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Union
from datetime import datetime
import asyncio
import time
import warnings
import sys
import argparse
import json
import os

warnings.filterwarnings("ignore")

# ============= Configuration =============
try:
    from config import settings
    CONFIG_AVAILABLE = True
except ImportError:
    # Fallback settings
    class Settings:
        APP_NAME = "Knowledge System"
        SIMILARITY_THRESHOLD = 0.7
    settings = Settings()
    CONFIG_AVAILABLE = False
    print("ℹ️ Using fallback configuration")

# ============= Database =============
try:
    from database.postgres import db_manager
    DB_AVAILABLE = True
except ImportError as e:
    DB_AVAILABLE = False
    print(f"ℹ️ Database not available: {e}")
    
    # Dummy db_manager
    class DummyDB:
        def get_session(self):
            from contextlib import contextmanager
            @contextmanager
            def dummy_session():
                yield None
            return dummy_session()
        def init_db(self): pass
        def log_search(self, *args, **kwargs): pass
        def add_document(self, *args, **kwargs): pass
    db_manager = DummyDB()

# ============= Vector Store =============
try:
    from vector_store.faiss_index import faiss_store
    VECTOR_STORE_AVAILABLE = True
except ImportError as e:
    VECTOR_STORE_AVAILABLE = False
    print(f"ℹ️ Vector store not available: {e}")
    
    # Dummy faiss_store
    class DummyFAISS:
        def search(self, *args, **kwargs): return []
        def add_documents(self, *args, **kwargs): return []
        def load(self): pass
        def save(self): pass
        @property
        def index(self):
            class DummyIndex:
                ntotal = 0
            return DummyIndex()
        @property
        def documents(self): return {}
    faiss_store = DummyFAISS()

# ============= Knowledge Graph =============
try:
    from knowledge_graph.graph_builder import knowledge_graph
    KG_AVAILABLE = True
except ImportError as e:
    KG_AVAILABLE = False
    print(f"ℹ️ Knowledge graph not available: {e}")
    
    # Dummy knowledge_graph
    class DummyKG:
        def query_related_documents(self, *args, **kwargs): return []
        def add_document_to_graph(self, *args, **kwargs): pass
        def close(self): pass
        def driver(self):
            class DummyDriver:
                def session(self): 
                    class DummySession:
                        def __enter__(self): return self
                        def __exit__(self, *args): pass
                        def run(self, *args, **kwargs): 
                            class DummyResult:
                                def single(self): return None
                            return DummyResult()
                    return DummySession()
            return DummyDriver()
    knowledge_graph = DummyKG()

# ============= LLM Generator =============
try:
    from llm.generator import llm_generator
    LLM_AVAILABLE = True
except ImportError as e:
    LLM_AVAILABLE = False
    print(f"ℹ️ LLM generator not available: {e}")
    
    # Dummy llm_generator
    class DummyLLM:
        async def generate_answer(self, query, context):
            return {
                "answer": "LLM generation is not available. Install dependencies to enable.",
                "model": "none",
                "tokens": 0
            }
    llm_generator = DummyLLM()

# ============= Scheduler =============
try:
    from scheduler.auto_refresh import scheduled_refresh, AutoRefreshScheduler
    SCHEDULER_AVAILABLE = True
    print("✅ Scheduler loaded")
except ImportError as e:
    SCHEDULER_AVAILABLE = False
    print(f"ℹ️ Scheduler not available: {e}")
    
    # Dummy scheduler functions
    async def scheduled_refresh():
        return {"status": "scheduler_disabled", "message": "Install celery to enable auto-refresh"}
    class AutoRefreshScheduler:
        async def refresh_all_sources(self):
            return {"status": "scheduler_disabled"}

# ============= Web Search =============
try:
    from crawler.web_search import WebSearchAPI
    WEB_SEARCH_AVAILABLE = True
except ImportError:
    WEB_SEARCH_AVAILABLE = False
    print("ℹ️ Web search not available")
    
    # Dummy WebSearchAPI
    class WebSearchAPI:
        async def search_all(self, query):
            return []

# ============= Wikipedia =============
try:
    from crawler.wikipedia import WikipediaCrawler
    WIKIPEDIA_AVAILABLE = True
except ImportError:
    WIKIPEDIA_AVAILABLE = False
    print("ℹ️ Wikipedia crawler not available")
    
    # Dummy WikipediaCrawler
class WikipediaCrawler:
    """Wikipedia content crawler - FULLY FIXED"""
    
    def __init__(self):
        self.headers = {
            "User-Agent": "Knowledge-System/1.0 (educational project)",
            "Accept": "application/json"
        }
    
    async def fetch_summary(self, query: str) -> tuple[Optional[str], Optional[str]]:
        """Fetch page summary from Wikipedia"""
        print(f"🔍 Searching Wikipedia for: {query}")
        
        # ✅ FIX 1: Correct URL (no double slash)
        search_url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json"  # ✅ FIX 2: No quote, just json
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
    
    async def fetch_page_summary(self, page_title: str) -> tuple[Optional[str], Optional[str]]:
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
                    
        except Exception as e:
            print(f"⚠️ Wikipedia article fetch error: {e}")
            return None


# Global instance
wikipedia_crawler = WikipediaCrawler()

# Compatibility function
async def fetch_from_web(query: str):
    """Async wrapper for WikipediaCrawler"""
    return await wikipedia_crawler.fetch_summary(query)

# ============= arXiv =============
try:
    from crawler.arxiv import ArxivCrawler
    ARXIV_AVAILABLE = True
except ImportError:
    ARXIV_AVAILABLE = False
    print("ℹ️ arXiv crawler not available")
    
    # Dummy ArxivCrawler
    class ArxivCrawler:
        async def search_papers(self, query, max_results=5):
            return []

# ============= FastAPI Initialization =============
app = FastAPI(
    title=getattr(settings, 'APP_NAME', 'Knowledge System'),
    description="Knowledge System with Vector Search and Optional Components",
    version="3.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============= Request/Response Models =============

class SearchQuery(BaseModel):
    query: str
    k: int = 5
    threshold: Optional[float] = None
    use_llm: bool = False
    include_sources: List[str] = ["local"]

class DocumentResponse(BaseModel):
    id: Optional[int] = None
    title: str
    content: str
    summary: Optional[str] = None
    source: str = "unknown"
    source_url: Optional[str] = None
    similarity_score: Optional[float] = None
    published_date: Optional[datetime] = None

class SearchResponse(BaseModel):
    query: str
    results: List[DocumentResponse]
    llm_answer: Optional[Dict] = None
    search_time: float
    total_results: int
    components: Dict = {
        "database": DB_AVAILABLE,
        "vector_store": VECTOR_STORE_AVAILABLE,
        "knowledge_graph": KG_AVAILABLE,
        "llm": LLM_AVAILABLE,
        "scheduler": SCHEDULER_AVAILABLE
    }

class CrawlRequest(BaseModel):
    query: str
    sources: List[str] = ["wikipedia"]
    store_results: bool = True

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    components: Dict
    documents_count: int = 0
    vector_size: int = 0

# ============= API Endpoints =============

@app.get("/")
async def root():
    """Root endpoint - system status"""
    return {
        "app": getattr(settings, 'APP_NAME', 'Knowledge System'),
        "version": "3.0.0",
        "status": "operational",
        "components": {
            "database": "✅" if DB_AVAILABLE else "❌",
            "vector_store": "✅" if VECTOR_STORE_AVAILABLE else "❌",
            "knowledge_graph": "✅" if KG_AVAILABLE else "❌",
            "llm": "✅" if LLM_AVAILABLE else "❌",
            "scheduler": "✅" if SCHEDULER_AVAILABLE else "❌",
            "wikipedia": "✅" if WIKIPEDIA_AVAILABLE else "❌",
            "web_search": "✅" if WEB_SEARCH_AVAILABLE else "❌",
            "arxiv": "✅" if ARXIV_AVAILABLE else "❌"
        },
        "message": "Knowledge System is running!"
    }

@app.post("/search", response_model=SearchResponse)
async def search(request: SearchQuery, background_tasks: BackgroundTasks):
    """Hybrid search across available sources"""
    return await perform_search(request, background_tasks)

@app.post("/crawl")
async def crawl_sources(request: CrawlRequest):
    """Manually trigger crawling of specific sources"""
    return await perform_crawl(request)

@app.get("/graph/query")
async def graph_query(topic: str = Query(...), limit: int = 10):
    """Query knowledge graph for related documents"""
    if not KG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Knowledge graph not available")
    
    try:
        results = knowledge_graph.query_related_documents(topic, limit)
        return {"topic": topic, "related_documents": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/graph/entities/{entity}")
async def get_entity(entity: str):
    """Get entity details from knowledge graph"""
    if not KG_AVAILABLE:
        raise HTTPException(status_code=503, detail="Knowledge graph not available")
    
    try:
        with knowledge_graph.driver.session() as session:
            result = session.run(
                """
                MATCH (e:Entity {name: $name})
                OPTIONAL MATCH (e)-[r]-(connected)
                RETURN e, count(r) as connections
                """,
                name=entity
            )
            data = result.single()
            
            if not data:
                raise HTTPException(status_code=404, detail="Entity not found")
            
            return {
                "entity": entity,
                "connections": data['connections']
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/admin/refresh")
async def trigger_refresh():
    """Trigger manual refresh of all sources"""
    if not SCHEDULER_AVAILABLE:
        return {
            "status": "scheduler_not_available",
            "message": "Install Celery and Redis to enable auto-refresh",
            "timestamp": datetime.now().isoformat()
        }
    
    try:
        result = await scheduled_refresh()
        return {
            "status": "refresh_triggered",
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "refresh_failed",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        components={
            "database": DB_AVAILABLE,
            "vector_store": VECTOR_STORE_AVAILABLE,
            "knowledge_graph": KG_AVAILABLE,
            "llm": LLM_AVAILABLE,
            "scheduler": SCHEDULER_AVAILABLE,
            "wikipedia": WIKIPEDIA_AVAILABLE,
            "web_search": WEB_SEARCH_AVAILABLE,
            "arxiv": ARXIV_AVAILABLE
        },
        documents_count=len(getattr(faiss_store, 'documents', {})),
        vector_size=getattr(faiss_store.index, 'ntotal', 0)
    )

# ============= Core Search Logic (Shared between Web and Terminal) =============

async def perform_search(request, background_tasks=None):
    """Core search functionality used by both web API and terminal"""
    start_time = time.time()
    
    all_results = []
    llm_answer = None
    
    # 1. Search local FAISS index
    if "local" in request.include_sources and VECTOR_STORE_AVAILABLE:
        try:
            local_results = faiss_store.search(
                request.query, 
                k=request.k, 
                threshold=request.threshold or getattr(settings, 'SIMILARITY_THRESHOLD', 0.7)
            )
            all_results.extend(local_results)
        except Exception as e:
            print(f"⚠️ Local search failed: {e}")
    
    # 2. Search web sources if not enough local results
    if len(all_results) < 3 and background_tasks:
        if "wikipedia" in request.include_sources and WIKIPEDIA_AVAILABLE:
            background_tasks.add_task(fetch_wikipedia, request.query)
        if "web" in request.include_sources and WEB_SEARCH_AVAILABLE:
            background_tasks.add_task(fetch_web_search, request.query)
        if "arxiv" in request.include_sources and ARXIV_AVAILABLE:
            background_tasks.add_task(fetch_arxiv, request.query)
    
    # 3. Generate LLM answer if requested and available
    if request.use_llm and LLM_AVAILABLE and all_results:
        try:
            llm_answer = await llm_generator.generate_answer(request.query, all_results[:3])
        except Exception as e:
            print(f"⚠️ LLM generation failed: {e}")
            llm_answer = {"answer": "LLM generation failed", "error": str(e)}
    
    # 4. Log search to PostgreSQL if available
    if DB_AVAILABLE:
        try:
            with db_manager.get_session() as session:
                db_manager.log_search(
                    session,
                    query=request.query,
                    user_id="anonymous",
                    response_time=time.time() - start_time,
                    result_count=len(all_results)
                )
        except Exception as e:
            print(f"⚠️ Failed to log search: {e}")
    
    return SearchResponse(
        query=request.query,
        results=[DocumentResponse(**r) for r in all_results[:request.k]],
        llm_answer=llm_answer,
        search_time=time.time() - start_time,
        total_results=len(all_results)
    )

async def perform_crawl(request):
    """Core crawl functionality used by both web API and terminal"""
    results = []
    
    if "wikipedia" in request.sources and WIKIPEDIA_AVAILABLE:
        try:
            wiki = WikipediaCrawler()
            title, content = await wiki.fetch_summary(request.query)
            if title and content:
                results.append({
                    "title": title,
                    "content": content[:500] + "...",
                    "source": "Wikipedia",
                    "source_url": f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                })
                
                if request.store_results and DB_AVAILABLE and VECTOR_STORE_AVAILABLE:
                    with db_manager.get_session() as session:
                        db_manager.add_document(session, {
                            'title': title,
                            'content': content,
                            'source': 'Wikipedia',
                            'source_url': f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                        })
                        faiss_store.add_documents([{
                            'title': title,
                            'content': content,
                            'source': 'Wikipedia'
                        }])
        except Exception as e:
            print(f"⚠️ Wikipedia crawl failed: {e}")
    
    if "web" in request.sources and WEB_SEARCH_AVAILABLE:
        try:
            web_search = WebSearchAPI()
            web_results = await web_search.search_all(request.query)
            results.extend(web_results[:3])
        except Exception as e:
            print(f"⚠️ Web search failed: {e}")
    
    if "arxiv" in request.sources and ARXIV_AVAILABLE:
        try:
            arxiv = ArxivCrawler()
            papers = await arxiv.search_papers(request.query, max_results=3)
            results.extend(papers)
        except Exception as e:
            print(f"⚠️ arXiv crawl failed: {e}")
    
    return {
        "query": request.query,
        "results_found": len(results),
        "sources": request.sources,
        "stored": request.store_results,
        "results": results[:5]
    }

# ============= Background Tasks =============

async def fetch_wikipedia(query: str):
    """Background task to fetch Wikipedia content"""
    if not WIKIPEDIA_AVAILABLE:
        return
    
    try:
        wiki = WikipediaCrawler()
        title, content = await wiki.fetch_summary(query)
        if title and content and DB_AVAILABLE and VECTOR_STORE_AVAILABLE:
            with db_manager.get_session() as session:
                db_manager.add_document(session, {
                    'title': title,
                    'content': content,
                    'source': 'Wikipedia',
                    'source_url': f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                })
                faiss_store.add_documents([{
                    'title': title,
                    'content': content,
                    'source': 'Wikipedia'
                }])
            print(f"✅ Background fetch: Added Wikipedia article '{title}'")
    except Exception as e:
        print(f"⚠️ Background Wikipedia fetch failed: {e}")

async def fetch_web_search(query: str):
    """Background task to fetch web search results"""
    if not WEB_SEARCH_AVAILABLE:
        return
    
    try:
        web_search = WebSearchAPI()
        results = await web_search.search_all(query)
        
        if results and DB_AVAILABLE and VECTOR_STORE_AVAILABLE:
            with db_manager.get_session() as session:
                for result in results[:2]:
                    db_manager.add_document(session, result)
                    faiss_store.add_documents([result])
            print(f"✅ Background fetch: Added {len(results[:2])} web results")
    except Exception as e:
        print(f"⚠️ Background web search failed: {e}")

async def fetch_arxiv(query: str):
    """Background task to fetch arXiv papers"""
    if not ARXIV_AVAILABLE:
        return
    
    try:
        arxiv = ArxivCrawler()
        papers = await arxiv.search_papers(query, max_results=2)
        
        if papers and DB_AVAILABLE and VECTOR_STORE_AVAILABLE:
            with db_manager.get_session() as session:
                for paper in papers:
                    db_manager.add_document(session, paper)
                    faiss_store.add_documents([paper])
            print(f"✅ Background fetch: Added {len(papers)} arXiv papers")
    except Exception as e:
        print(f"⚠️ Background arXiv fetch failed: {e}")

# ============= Startup/Shutdown =============

@app.on_event("startup")
async def startup_event():
    """Initialize components on startup"""
    print("\n" + "=" * 60)
    print(f"🚀 Starting {getattr(settings, 'APP_NAME', 'Knowledge System')}")
    print("=" * 60)
    
    # Initialize database
    if DB_AVAILABLE:
        try:
            db_manager.init_db()
            print("✅ Database initialized")
        except Exception as e:
            print(f"⚠️ Database initialization failed: {e}")
    else:
        print("ℹ️ Database not available")
    
    # Load FAISS index
    if VECTOR_STORE_AVAILABLE:
        try:
            faiss_store.load()
            print(f"✅ Vector store loaded: {len(faiss_store.documents)} documents")
        except Exception as e:
            print(f"⚠️ Vector store load failed: {e}")
    else:
        print("ℹ️ Vector store not available")
    
    print("\n📊 Component Status:")
    print(f"   • Database:       {'✅' if DB_AVAILABLE else '❌'}")
    print(f"   • Vector Store:   {'✅' if VECTOR_STORE_AVAILABLE else '❌'}")
    print(f"   • Knowledge Graph:{'✅' if KG_AVAILABLE else '❌'}")
    print(f"   • LLM:           {'✅' if LLM_AVAILABLE else '❌'}")
    print(f"   • Scheduler:     {'✅' if SCHEDULER_AVAILABLE else '❌'}")
    print(f"   • Wikipedia:     {'✅' if WIKIPEDIA_AVAILABLE else '❌'}")
    print(f"   • Web Search:    {'✅' if WEB_SEARCH_AVAILABLE else '❌'}")
    print(f"   • arXiv:         {'✅' if ARXIV_AVAILABLE else '❌'}")
    
    print("\n" + "=" * 60)
    print("✅ System ready!")
    print("=" * 60)

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    print("\n📤 Shutting down...")
    
    if VECTOR_STORE_AVAILABLE:
        try:
            faiss_store.save()
            print("✅ Vector store saved")
        except Exception as e:
            print(f"⚠️ Failed to save vector store: {e}")
    
    if KG_AVAILABLE:
        try:
            knowledge_graph.close()
            print("✅ Knowledge graph connection closed")
        except Exception as e:
            print(f"⚠️ Failed to close knowledge graph: {e}")
    
    print("👋 Goodbye!")

# ============= TERMINAL/COMMAND LINE INTERFACE =============

def terminal_menu():
    """Display interactive terminal menu"""
    print("\n" + "=" * 60)
    print("🔍 KNOWLEDGE SYSTEM - TERMINAL MODE")
    print("=" * 60)
    print("\nAvailable Commands:")
    print("  1. 🔍 Search documents")
    print("  2. 🌐 Crawl Wikipedia/Web")
    print("  3. 📊 Check system health")
    print("  4. 🧠 Query knowledge graph")
    print("  5. 📋 List available components")
    print("  6. 🚀 Start web server")
    print("  7. ❌ Exit")
    print("=" * 60)

async def terminal_search():
    """Interactive search in terminal"""
    print("\n🔍 SEARCH MODE")
    print("-" * 40)
    
    query = input("Enter your search query: ").strip()
    if not query:
        print("❌ Query cannot be empty")
        return
    
    try:
        k = int(input("Number of results (default 5): ").strip() or "5")
    except:
        k = 5
    
    use_llm = input("Use LLM to generate answer? (y/N): ").strip().lower() == 'y'
    
    print("\nAvailable sources: local, wikipedia, web, arxiv")
    sources_input = input("Sources to search (comma-separated, default: local): ").strip()
    sources = [s.strip() for s in sources_input.split(",")] if sources_input else ["local"]
    
    request = SearchQuery(
        query=query,
        k=k,
        use_llm=use_llm,
        include_sources=sources
    )
    
    print(f"\n⏳ Searching for '{query}'...")
    response = await perform_search(request, None)
    
    print("\n" + "=" * 60)
    print(f"📊 SEARCH RESULTS for: {response.query}")
    print(f"⏱️  Time: {response.search_time:.3f}s | Total results: {response.total_results}")
    print("=" * 60)
    
    for i, doc in enumerate(response.results, 1):
        print(f"\n📄 Result {i}: {doc.title}")
        print(f"   Source: {doc.source}")
        print(f"   Score: {doc.similarity_score:.3f}" if doc.similarity_score else "")
        print(f"   Content: {doc.content[:200]}..." if len(doc.content) > 200 else f"   Content: {doc.content}")
        if doc.source_url:
            print(f"   URL: {doc.source_url}")
    
    if response.llm_answer:
        print("\n🤖 LLM GENERATED ANSWER:")
        print("-" * 40)
        print(response.llm_answer.get('answer', 'No answer generated'))
    
    input("\nPress Enter to continue...")

async def terminal_crawl():
    """Interactive crawling in terminal"""
    print("\n🌐 CRAWL MODE")
    print("-" * 40)
    
    query = input("Enter topic to crawl: ").strip()
    if not query:
        print("❌ Query cannot be empty")
        return
    
    print("\nAvailable sources: wikipedia, web, arxiv")
    sources_input = input("Sources to crawl (comma-separated, default: wikipedia): ").strip()
    sources = [s.strip() for s in sources_input.split(",")] if sources_input else ["wikipedia"]
    
    store = input("Store results in database? (Y/n): ").strip().lower() != 'n'
    
    request = CrawlRequest(
        query=query,
        sources=sources,
        store_results=store
    )
    
    print(f"\n⏳ Crawling for '{query}'...")
    response = await perform_crawl(request)
    
    print("\n" + "=" * 60)
    print(f"🌍 CRAWL RESULTS for: {response['query']}")
    print(f"📊 Results found: {response['results_found']}")
    print(f"💾 Stored in DB: {'Yes' if response['stored'] else 'No'}")
    print("=" * 60)
    
    for i, result in enumerate(response['results'], 1):
        print(f"\n📄 Result {i}: {result.get('title', 'Untitled')}")
        print(f"   Source: {result.get('source', 'Unknown')}")
        if 'content' in result:
            preview = result['content'][:200] + "..." if len(result['content']) > 200 else result['content']
            print(f"   Content: {preview}")
        if 'source_url' in result:
            print(f"   URL: {result['source_url']}")
    
    input("\nPress Enter to continue...")

async def terminal_health():
    """Display system health in terminal"""
    print("\n📊 SYSTEM HEALTH")
    print("-" * 40)
    
    health = HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        components={
            "database": DB_AVAILABLE,
            "vector_store": VECTOR_STORE_AVAILABLE,
            "knowledge_graph": KG_AVAILABLE,
            "llm": LLM_AVAILABLE,
            "scheduler": SCHEDULER_AVAILABLE,
            "wikipedia": WIKIPEDIA_AVAILABLE,
            "web_search": WEB_SEARCH_AVAILABLE,
            "arxiv": ARXIV_AVAILABLE
        },
        documents_count=len(getattr(faiss_store, 'documents', {})),
        vector_size=getattr(faiss_store.index, 'ntotal', 0)
    )
    
    print(f"Status: {'✅' if health.status == 'healthy' else '❌'} {health.status}")
    print(f"Timestamp: {health.timestamp}")
    print(f"Documents in store: {health.documents_count}")
    print(f"Vectors in index: {health.vector_size}")
    print("\nComponent Status:")
    for component, available in health.components.items():
        status = "✅" if available else "❌"
        print(f"  {status} {component.replace('_', ' ').title()}")
    
    input("\nPress Enter to continue...")

async def terminal_graph_query():
    """Query knowledge graph from terminal"""
    if not KG_AVAILABLE:
        print("\n❌ Knowledge graph is not available")
        input("\nPress Enter to continue...")
        return
    
    print("\n🧠 KNOWLEDGE GRAPH QUERY")
    print("-" * 40)
    
    topic = input("Enter topic to query: ").strip()
    if not topic:
        print("❌ Topic cannot be empty")
        return
    
    try:
        limit = int(input("Max results (default 10): ").strip() or "10")
    except:
        limit = 10
    
    print(f"\n⏳ Querying graph for '{topic}'...")
    
    try:
        results = knowledge_graph.query_related_documents(topic, limit)
        
        print("\n" + "=" * 60)
        print(f"🧠 RELATED DOCUMENTS for: {topic}")
        print(f"📊 Results found: {len(results)}")
        print("=" * 60)
        
        for i, doc in enumerate(results, 1):
            print(f"\n{i}. {doc.get('title', 'Untitled')}")
            if 'source' in doc:
                print(f"   Source: {doc['source']}")
            if 'similarity' in doc:
                print(f"   Similarity: {doc['similarity']:.3f}")
    except Exception as e:
        print(f"❌ Query failed: {e}")
    
    input("\nPress Enter to continue...")

def list_components():
    """List available components"""
    print("\n📋 AVAILABLE COMPONENTS")
    print("-" * 40)
    print(f"Database:       {'✅' if DB_AVAILABLE else '❌'}")
    print(f"Vector Store:   {'✅' if VECTOR_STORE_AVAILABLE else '❌'}")
    print(f"Knowledge Graph:{'✅' if KG_AVAILABLE else '❌'}")
    print(f"LLM:           {'✅' if LLM_AVAILABLE else '❌'}")
    print(f"Scheduler:     {'✅' if SCHEDULER_AVAILABLE else '❌'}")
    print(f"Wikipedia:     {'✅' if WIKIPEDIA_AVAILABLE else '❌'}")
    print(f"Web Search:    {'✅' if WEB_SEARCH_AVAILABLE else '❌'}")
    print(f"arXiv:         {'✅' if ARXIV_AVAILABLE else '❌'}")
    input("\nPress Enter to continue...")

def start_web_server():
    """Start the FastAPI web server"""
    print("\n🚀 Starting web server...")
    print("📝 API documentation will be available at: http://localhost:8000/docs")
    print("🔍 API root: http://localhost:8000")
    print("\n⚠️  Press Ctrl+C to stop the server and return to terminal menu")
    print("=" * 60)
    
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

async def terminal_mode():
    """Main terminal interactive loop"""
    while True:
        terminal_menu()
        choice = input("\nSelect an option (1-7): ").strip()
        
        if choice == '1':
            await terminal_search()
        elif choice == '2':
            await terminal_crawl()
        elif choice == '3':
            await terminal_health()
        elif choice == '4':
            await terminal_graph_query()
        elif choice == '5':
            list_components()
        elif choice == '6':
            start_web_server()
        elif choice == '7':
            print("\n👋 Goodbye!")
            sys.exit(0)
        else:
            print("\n❌ Invalid option. Please try again.")

def command_line_mode(args):
    """Handle command-line arguments for non-interactive use"""
    asyncio.run(command_line_async(args))

async def command_line_async(args):
    """Async version of command line mode"""
    if args.command == 'search':
        request = SearchQuery(
            query=args.query,
            k=args.k or 5,
            use_llm=args.llm,
            include_sources=args.sources or ["local"]
        )
        response = await perform_search(request, None)
        print(json.dumps(response.dict(), indent=2, default=str))
    
    elif args.command == 'crawl':
        request = CrawlRequest(
            query=args.query,
            sources=args.sources or ["wikipedia"],
            store_results=not args.no_store
        )
        response = await perform_crawl(request)
        print(json.dumps(response, indent=2, default=str))
    
    elif args.command == 'health':
        health = HealthResponse(
            status="healthy",
            timestamp=datetime.now().isoformat(),
            components={
                "database": DB_AVAILABLE,
                "vector_store": VECTOR_STORE_AVAILABLE,
                "knowledge_graph": KG_AVAILABLE,
                "llm": LLM_AVAILABLE,
                "scheduler": SCHEDULER_AVAILABLE,
                "wikipedia": WIKIPEDIA_AVAILABLE,
                "web_search": WEB_SEARCH_AVAILABLE,
                "arxiv": ARXIV_AVAILABLE
            },
            documents_count=len(getattr(faiss_store, 'documents', {})),
            vector_size=getattr(faiss_store.index, 'ntotal', 0)
        )
        print(json.dumps(health.dict(), indent=2, default=str))
    
    elif args.command == 'serve':
        start_web_server()

# ============= Main Entry Point =============

if __name__ == "__main__":
    # Check if running with command line arguments
    if len(sys.argv) > 1:
        # Command line mode
        parser = argparse.ArgumentParser(description="Knowledge System - Terminal Interface")
        parser.add_argument("command", choices=["search", "crawl", "health", "serve", "interactive"],
                          help="Command to execute")
        parser.add_argument("--query", "-q", help="Search query")
        parser.add_argument("--k", "-k", type=int, help="Number of results")
        parser.add_argument("--llm", "-l", action="store_true", help="Use LLM for answers")
        parser.add_argument("--sources", "-s", nargs="+", help="Sources to search/crawl")
        parser.add_argument("--no-store", action="store_true", help="Don't store crawl results")
        
        args = parser.parse_args()
        
        if args.command == "interactive":
            # Interactive terminal mode
            asyncio.run(terminal_mode())
        else:
            # Single command mode
            command_line_mode(args)
    else:
        # No arguments - show menu
        print("\n" + "=" * 60)
        print("🔍 KNOWLEDGE SYSTEM")
        print("=" * 60)
        print("\nUsage options:")
        print("  1. Run in terminal mode: python main.py interactive")
        print("  2. Run web server: python main.py serve")
        print("  3. Single command: python main.py search --query \"python\"")
        print("\nStarting interactive mode by default...")
        print("=" * 60)
        
        # Default to interactive mode
        asyncio.run(terminal_mode())
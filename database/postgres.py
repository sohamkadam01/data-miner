# database/postgres.py
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from typing import Generator, Optional, Dict, List
from datetime import datetime
import os

from .models import Base, Document, Topic, SearchHistory, KnowledgeRelationship, DocumentVersion

class PostgreSQLManager:
    """PostgreSQL database manager"""
    
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self.connect()
    
    def connect(self):
        """Establish connection to PostgreSQL"""
        try:
            # Connection parameters
            host = os.getenv('POSTGRES_HOST', 'localhost')
            port = os.getenv('POSTGRES_PORT', '5432')
            db = os.getenv('POSTGRES_DB', 'ai_data_miner')
            user = os.getenv('POSTGRES_USER', 'postgres')
            password = os.getenv('POSTGRES_PASSWORD', 'soham')
            
            # Create engine
            self.engine = create_engine(
                f"postgresql://{user}:{password}@{host}:{port}/{db}",
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10
            )
            self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
            
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print(f"✅ Connected to PostgreSQL database: {db}")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to PostgreSQL: {e}")
            print("   Make sure PostgreSQL is running and the database exists.")
            return False
    
    def init_db(self):
        """Initialize database and create all tables"""
        try:
            # Create all tables
            Base.metadata.create_all(bind=self.engine)
            print("✅ Database tables created/verified successfully")
            
            # Verify tables
            from sqlalchemy import inspect
            inspector = inspect(self.engine)
            tables = inspector.get_table_names()
            print(f"📋 Tables: {', '.join(tables)}")
            
        except Exception as e:
            print(f"❌ Failed to initialize database: {e}")
            raise
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Get database session"""
        if not self.SessionLocal:
            raise Exception("Database not connected")
        
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    # ============= Document Operations =============
    
    def add_document(self, session: Session, document_data: dict) -> Optional[Document]:
        """Add a new document or update existing"""
        try:
            # Check if exists by URL
            if document_data.get('source_url'):
                existing = session.query(Document).filter(
                    Document.source_url == document_data['source_url']
                ).first()
                
                if existing:
                    # Update existing document
                    for key, value in document_data.items():
                        if hasattr(existing, key) and value is not None:
                            setattr(existing, key, value)
                    existing.updated_at = datetime.utcnow()
                    session.flush()
                    return existing
            
            # Create new document
            document = Document(**document_data)
            session.add(document)
            session.flush()
            return document
            
        except Exception as e:
            print(f"⚠️ Failed to add document: {e}")
            return None
    
    def get_document(self, session: Session, doc_id: int) -> Optional[Document]:
        """Get document by ID"""
        return session.query(Document).filter(Document.id == doc_id).first()
    
    def get_document_by_uuid(self, session: Session, uuid: str) -> Optional[Document]:
        """Get document by UUID"""
        return session.query(Document).filter(Document.uuid == uuid).first()
    
    def search_documents(self, session: Session, query: str, limit: int = 10) -> List[Document]:
        """Full-text search in documents"""
        return session.query(Document).filter(
            Document.title.ilike(f'%{query}%') | 
            Document.content.ilike(f'%{query}%')
        ).limit(limit).all()
    
    def delete_document(self, session: Session, doc_id: int) -> bool:
        """Delete document by ID"""
        try:
            doc = session.query(Document).filter(Document.id == doc_id).first()
            if doc:
                session.delete(doc)
                return True
            return False
        except Exception as e:
            print(f"⚠️ Failed to delete document: {e}")
            return False
    
    # ============= Topic Operations =============
    
    def add_topic(self, session: Session, name: str, category: str = 'general') -> Optional[Topic]:
        """Add a new topic"""
        try:
            topic = session.query(Topic).filter(Topic.name == name).first()
            if not topic:
                topic = Topic(name=name, category=category)
                session.add(topic)
                session.flush()
            else:
                # Increment popularity
                topic.popularity += 1
            return topic
        except Exception as e:
            print(f"⚠️ Failed to add topic: {e}")
            return None
    
    def get_or_create_topic(self, session: Session, name: str, category: str = 'general') -> Topic:
        """Get existing topic or create new one"""
        topic = session.query(Topic).filter(Topic.name == name).first()
        if not topic:
            topic = Topic(name=name, category=category)
            session.add(topic)
            session.flush()
        return topic
    
    def link_document_topic(self, session: Session, document_id: int, topic_id: int, relevance: float = 1.0):
        """Link document to topic"""
        try:
            stmt = document_topics.insert().values(
                document_id=document_id,
                topic_id=topic_id,
                relevance=relevance
            ).on_conflict_do_nothing()
            session.execute(stmt)
        except Exception as e:
            print(f"⚠️ Failed to link document to topic: {e}")
    
    # ============= Search History Operations =============
    
    def log_search(self, session: Session, query: str, user_id: str = 'anonymous',
                   response_time: float = 0, result_count: int = 0, 
                   feedback_score: int = None, params: dict = None):
        """Log search query"""
        try:
            search_log = SearchHistory(
                query=query,
                user_id=user_id,
                timestamp=datetime.utcnow(),
                response_time=response_time,
                result_count=result_count,
                feedback_score=feedback_score,
                search_params=params
            )
            session.add(search_log)
            session.flush()
            return search_log
        except Exception as e:
            print(f"⚠️ Failed to log search: {e}")
            return None
    
    def get_search_history(self, session: Session, limit: int = 50) -> List[SearchHistory]:
        """Get recent search history"""
        return session.query(SearchHistory).order_by(
            SearchHistory.timestamp.desc()
        ).limit(limit).all()
    
    # ============= Knowledge Relationship Operations =============
    
    def add_relationship(self, session: Session, source_id: int, target_id: int,
                        rel_type: str, strength: float = 1.0) -> Optional[KnowledgeRelationship]:
        """Add relationship between documents"""
        try:
            rel = KnowledgeRelationship(
                source_id=source_id,
                target_id=target_id,
                relationship_type=rel_type,
                strength=strength
            )
            session.add(rel)
            session.flush()
            return rel
        except Exception as e:
            print(f"⚠️ Failed to add relationship: {e}")
            return None
    
    def get_relationships(self, session: Session, doc_id: int) -> List[KnowledgeRelationship]:
        """Get all relationships for a document"""
        return session.query(KnowledgeRelationship).filter(
            (KnowledgeRelationship.source_id == doc_id) | 
            (KnowledgeRelationship.target_id == doc_id)
        ).all()
    
    # ============= Statistics =============
    
    def get_statistics(self, session: Session) -> dict:
        """Get database statistics"""
        stats = {}
        
        # Document count
        stats['total_documents'] = session.query(Document).count()
        
        # Documents by source
        from sqlalchemy import func
        source_counts = session.query(
            Document.source, func.count(Document.id)
        ).group_by(Document.source).all()
        stats['documents_by_source'] = dict(source_counts)
        
        # Topics count
        stats['total_topics'] = session.query(Topic).count()
        
        # Popular topics
        popular_topics = session.query(Topic).order_by(
            Topic.popularity.desc()
        ).limit(10).all()
        stats['popular_topics'] = [t.name for t in popular_topics]
        
        # Search history stats
        stats['total_searches'] = session.query(SearchHistory).count()
        
        # Today's searches
        today = datetime.utcnow().date()
        stats['searches_today'] = session.query(SearchHistory).filter(
            func.date(SearchHistory.timestamp) == today
        ).count()
        
        return stats

# Create global instance
db_manager = PostgreSQLManager()
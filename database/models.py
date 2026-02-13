# database/models.py
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, JSON, Boolean, ForeignKey, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()

# Many-to-many relationship between documents and topics
document_topics = Table(
    'document_topics',
    Base.metadata,
    Column('document_id', Integer, ForeignKey('documents.id', ondelete='CASCADE')),
    Column('topic_id', Integer, ForeignKey('topics.id', ondelete='CASCADE'))
)

class Document(Base):
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True)
    uuid = Column(String(36), default=lambda: str(uuid.uuid4()), unique=True)
    title = Column(String(500), nullable=False)
    content = Column(Text)
    summary = Column(Text)
    source = Column(String(100))
    source_url = Column(String(500))
    author = Column(String(200))
    published_date = Column(DateTime)
    fetched_date = Column(DateTime, default=datetime.utcnow)
    
    # Vector embedding (reference)
    embedding_id = Column(String(100))
    
    # Metadata
    language = Column(String(10), default='en')
    word_count = Column(Integer)
    sentiment_score = Column(Float)
    relevance_score = Column(Float)
    
    # Categorization
    category = Column(String(100))
    tags = Column(JSON)
    
    # Relationships
    topics = relationship("Topic", secondary=document_topics, back_populates="documents")
    versions = relationship("DocumentVersion", back_populates="document", cascade="all, delete-orphan")
    relationships_from = relationship("KnowledgeRelationship", 
                                    foreign_keys="[KnowledgeRelationship.source_id]",
                                    back_populates="source_document",
                                    cascade="all, delete-orphan")
    relationships_to = relationship("KnowledgeRelationship",
                                  foreign_keys="[KnowledgeRelationship.target_id]",
                                  back_populates="target_document",
                                  cascade="all, delete-orphan")

class DocumentVersion(Base):
    __tablename__ = 'document_versions'
    
    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey('documents.id', ondelete='CASCADE'))
    version = Column(Integer)
    content_hash = Column(String(64))
    content = Column(Text)
    changes_summary = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    document = relationship("Document", back_populates="versions")

class Topic(Base):
    __tablename__ = 'topics'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(200), unique=True, nullable=False)
    description = Column(Text)
    category = Column(String(100))
    popularity = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    documents = relationship("Document", secondary=document_topics, back_populates="topics")

class SearchHistory(Base):
    __tablename__ = 'search_history'
    
    id = Column(Integer, primary_key=True)
    query = Column(String(500), nullable=False)
    user_id = Column(String(100), default='anonymous')
    timestamp = Column(DateTime, default=datetime.utcnow)
    response_time = Column(Float)  # in seconds
    result_count = Column(Integer, default=0)
    feedback_score = Column(Integer)  # User rating (1-5)
    search_params = Column(JSON)

class KnowledgeRelationship(Base):
    __tablename__ = 'knowledge_relationships'
    
    id = Column(Integer, primary_key=True)
    source_id = Column(Integer, ForeignKey('documents.id', ondelete='CASCADE'))
    target_id = Column(Integer, ForeignKey('documents.id', ondelete='CASCADE'))
    relationship_type = Column(String(50))  # 'related', 'contradicts', 'supports', 'cites'
    strength = Column(Float, default=1.0)  # Confidence score
    discovered_at = Column(DateTime, default=datetime.utcnow)
    
    source_document = relationship("Document", foreign_keys=[source_id], back_populates="relationships_from")
    target_document = relationship("Document", foreign_keys=[target_id], back_populates="relationships_to")
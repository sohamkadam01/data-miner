from neo4j import GraphDatabase
import networkx as nx
from typing import List, Dict, Set, Tuple
import spacy
from collections import Counter
import re

from config import settings

class KnowledgeGraphBuilder:
    def __init__(self):
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        
        # Load NLP model
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except:
            import subprocess
            subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"])
            self.nlp = spacy.load("en_core_web_sm")
    
    def close(self):
        self.driver.close()
    
    def extract_entities(self, text: str) -> List[Dict]:
        """Extract entities from text using spaCy"""
        doc = self.nlp(text[:5000])  # Limit for performance
        
        entities = []
        for ent in doc.ents:
            entities.append({
                'text': ent.text,
                'label': ent.label_,
                'start': ent.start_char,
                'end': ent.end_char
            })
        
        return entities
    
    def extract_relationships(self, doc_id: int, text: str) -> List[Dict]:
        """Extract relationships between entities"""
        doc = self.nlp(text[:5000])
        
        relationships = []
        
        # Extract subject-verb-object triples
        for token in doc:
            if token.dep_ == "ROOT" and token.pos_ == "VERB":
                subject = None
                obj = None
                
                for child in token.children:
                    if child.dep_ in ["nsubj", "nsubjpass"]:
                        subject = child.text
                    elif child.dep_ in ["dobj", "pobj"]:
                        obj = child.text
                
                if subject and obj:
                    relationships.append({
                        'source': subject,
                        'relationship': token.lemma_,
                        'target': obj,
                        'confidence': 0.8
                    })
        
        return relationships
    
    def add_document_to_graph(self, doc_id: int, title: str, content: str, topics: List[str]):
        """Add document and its entities to Neo4j graph"""
        with self.driver.session() as session:
            # Create document node
            session.run(
                """
                MERGE (d:Document {id: $doc_id})
                SET d.title = $title,
                    d.content_preview = $content,
                    d.updated = datetime()
                """,
                doc_id=doc_id,
                title=title,
                content=content[:500]
            )
            
            # Create topic nodes and connect to document
            for topic in topics:
                session.run(
                    """
                    MERGE (t:Topic {name: $topic})
                    MERGE (d:Document {id: $doc_id})
                    MERGE (d)-[:ABOUT]->(t)
                    """,
                    topic=topic,
                    doc_id=doc_id
                )
            
            # Extract and add entities
            entities = self.extract_entities(content)
            for entity in entities:
                session.run(
                    """
                    MERGE (e:Entity {name: $name})
                    SET e.label = $label
                    WITH e
                    MATCH (d:Document {id: $doc_id})
                    MERGE (d)-[:MENTIONS {count: coalesce(e.count, 0) + 1}]->(e)
                    SET e.count = coalesce(e.count, 0) + 1
                    """,
                    name=entity['text'][:100],
                    label=entity['label'],
                    doc_id=doc_id
                )
            
            # Extract and add relationships
            relationships = self.extract_relationships(doc_id, content)
            for rel in relationships:
                session.run(
                    """
                    MERGE (s:Entity {name: $source})
                    MERGE (t:Entity {name: $target})
                    MERGE (s)-[r:RELATES_TO {type: $rel_type}]->(t)
                    SET r.confidence = $confidence,
                        r.count = coalesce(r.count, 0) + 1
                    """,
                    source=rel['source'],
                    target=rel['target'],
                    rel_type=rel['relationship'],
                    confidence=rel['confidence']
                )
    
    def query_related_documents(self, topic: str, limit: int = 10) -> List[Dict]:
        """Find documents related to a topic using graph traversal"""
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (t:Topic {name: $topic})<-[:ABOUT]-(d:Document)
                RETURN d.id as id, d.title as title, d.content_preview as preview
                LIMIT $limit
                """,
                topic=topic,
                limit=limit
            )
            
            return [dict(record) for record in result]
    
    def find_entity_connections(self, entity1: str, entity2: str) -> List[Dict]:
        """Find paths connecting two entities in the knowledge graph"""
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH path = shortestPath(
                    (e1:Entity {name: $entity1})-[*..5]-(e2:Entity {name: $entity2})
                )
                RETURN [node in nodes(path) | node.name] as entities,
                       [rel in relationships(path) | rel.type] as relationships
                """,
                entity1=entity1,
                entity2=entity2
            )
            
            return [dict(record) for record in result]

knowledge_graph = KnowledgeGraphBuilder()
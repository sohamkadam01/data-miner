import faiss
import numpy as np
import pickle
import os
from typing import List, Dict, Tuple, Optional
import json
from datetime import datetime

from config import settings
from .embeddings import EmbeddingGenerator

class FAISSDocumentStore:
    def __init__(self):
        self.dimension = settings.VECTOR_DIMENSION
        self.index = faiss.IndexFlatIP(self.dimension)  # Inner product for cosine similarity
        self.index = faiss.IndexIDMap2(self.index)  # Enable ID mapping
        self.embedding_generator = EmbeddingGenerator()
        
        # Metadata store
        self.documents = {}  # id -> document metadata
        self.next_id = 0
        
        # Load existing index
        self.load()
    
    def add_documents(self, documents: List[Dict]) -> List[int]:
        """Add multiple documents to FAISS index"""
        texts = [doc['content'][:1000] for doc in documents]  # Limit for speed
        embeddings = self.embedding_generator.generate(texts)
        
        # Generate IDs
        ids = np.arange(self.next_id, self.next_id + len(documents)).astype(np.int64)
        
        # Add to FAISS
        self.index.add_with_ids(embeddings, ids)
        
        # Store metadata
        for i, (doc_id, doc) in enumerate(zip(ids, documents)):
            doc['faiss_id'] = int(doc_id)
            doc['added_date'] = datetime.now().isoformat()
            self.documents[int(doc_id)] = doc
        
        self.next_id += len(documents)
        self.save()
        
        return ids.tolist()
    
    def search(self, query: str, k: int = 5, threshold: Optional[float] = None) -> List[Dict]:
        """Search for similar documents"""
        if self.index.ntotal == 0:
            return []
        
        # Generate query embedding
        query_embedding = self.embedding_generator.generate([query])
        
        # Search
        k = min(k, self.index.ntotal)
        distances, indices = self.index.search(query_embedding, k)
        
        # Apply threshold and return results
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx != -1 and idx in self.documents:
                similarity = float(dist)  # For inner product, higher is better
                
                if threshold and similarity < threshold:
                    continue
                
                doc = self.documents[int(idx)].copy()
                doc['similarity_score'] = similarity
                results.append(doc)
        
        return results
    
    def delete_document(self, doc_id: int):
        """Remove document from index"""
        if doc_id in self.documents:
            del self.documents[doc_id]
            # FAISS doesn't support direct deletion, we need to rebuild
            self._rebuild_index()
            self.save()
    
    def _rebuild_index(self):
        """Rebuild FAISS index from documents"""
        if not self.documents:
            self.index = faiss.IndexIDMap2(faiss.IndexFlatIP(self.dimension))
            return
        
        texts = [doc['content'][:1000] for doc in self.documents.values()]
        embeddings = self.embedding_generator.generate(texts)
        ids = np.array(list(self.documents.keys())).astype(np.int64)
        
        new_index = faiss.IndexIDMap2(faiss.IndexFlatIP(self.dimension))
        new_index.add_with_ids(embeddings, ids)
        self.index = new_index
    
    def save(self):
        """Save index and metadata"""
        # Save FAISS index
        faiss.write_index(self.index, settings.FAISS_INDEX_PATH)
        
        # Save metadata
        metadata_path = settings.FAISS_INDEX_PATH.replace('.index', '_metadata.json')
        with open(metadata_path, 'w') as f:
            json.dump({
                'documents': self.documents,
                'next_id': self.next_id
            }, f)
    
    def load(self):
        """Load index and metadata"""
        if os.path.exists(settings.FAISS_INDEX_PATH):
            self.index = faiss.read_index(settings.FAISS_INDEX_PATH)
            
            metadata_path = settings.FAISS_INDEX_PATH.replace('.index', '_metadata.json')
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    data = json.load(f)
                    self.documents = {int(k): v for k, v in data['documents'].items()}
                    self.next_id = data['next_id']

faiss_store = FAISSDocumentStore()
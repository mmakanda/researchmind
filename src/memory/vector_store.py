"""
Vector database for agent's long-term memory (Streamlit-safe)

Fixes:
- Prevents Qdrant local file-locking on Windows
- Ensures single instance across Streamlit reruns
- Fixed search API compatibility
"""

import time
import hashlib
from typing import List, Dict, Any, Optional

import streamlit as st
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, SearchRequest
from sentence_transformers import SentenceTransformer

from src.config import (
    QDRANT_PATH,
    QDRANT_COLLECTION,
    VECTOR_SIZE,
    EMBEDDING_MODEL,
)

# -------------------------------------------------------------------
# Cached singletons (CRITICAL for Streamlit)
# -------------------------------------------------------------------

@st.cache_resource(show_spinner=False)
def get_qdrant_client() -> QdrantClient:
    """Create ONE Qdrant local client per Streamlit session"""
    return QdrantClient(path=QDRANT_PATH)


@st.cache_resource(show_spinner=False)
def get_embedder() -> SentenceTransformer:
    """Load embedding model once"""
    return SentenceTransformer(EMBEDDING_MODEL)


class ResearchMemory:
    """
    Manages persistent vector memory for research results

    NOTE:
    - Qdrant local mode requires singleton usage
    - Streamlit reruns would otherwise cause file locks
    """

    def __init__(self):
        self.client = get_qdrant_client()
        self.embedder = get_embedder()
        self._initialize_collection()

    # -------------------------------------------------------------------
    # Internal helpers
    # -------------------------------------------------------------------

    def _initialize_collection(self) -> None:
        """Initialize the vector collection if it doesn't exist"""
        try:
            collections = self.client.get_collections().collections
            existing = [c.name for c in collections]

            if QDRANT_COLLECTION not in existing:
                self.client.create_collection(
                    collection_name=QDRANT_COLLECTION,
                    vectors_config=VectorParams(
                        size=VECTOR_SIZE,
                        distance=Distance.COSINE,
                    ),
                )
                print(f"✅ Created collection: {QDRANT_COLLECTION}")
        except Exception as e:
            print(f"Warning: Collection initialization issue: {e}")

    def _generate_id(self, text: str) -> str:
        """Generate unique ID from text content"""
        return hashlib.md5(text.encode()).hexdigest()

    # -------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------

    def store_research(
        self,
        question: str,
        findings: str,
        sources: List[Dict],
        metadata: Optional[Dict] = None,
    ) -> str:
        """
        Store research results in vector database
        
        Args:
            question: Research question
            findings: Research findings/report
            sources: List of source dictionaries
            metadata: Optional additional metadata
            
        Returns:
            ID of stored research
        """
        try:
            combined_text = f"Question: {question}\n\nFindings: {findings}"
            embedding = self.embedder.encode(combined_text).tolist()
            research_id = self._generate_id(combined_text)

            payload = {
                "question": question,
                "findings": findings,
                "sources": [s.get("url", "") for s in sources],
                "timestamp": time.time(),
                "char_count": len(findings),
                "num_sources": len(sources),
            }

            if metadata:
                payload.update(metadata)

            self.client.upsert(
                collection_name=QDRANT_COLLECTION,
                points=[
                    PointStruct(
                        id=research_id,
                        vector=embedding,
                        payload=payload,
                    )
                ],
            )

            print(f"💾 Stored research: {question[:50]}...")
            return research_id
            
        except Exception as e:
            print(f"❌ Error storing research: {e}")
            return ""

    def search_memory(
        self,
        query: str,
        limit: int = 5,
        score_threshold: float = 0.7,
    ) -> List[Dict[str, Any]]:
        """
        Search for similar past research
        
        Args:
            query: Search query
            limit: Maximum number of results
            score_threshold: Minimum similarity score
            
        Returns:
            List of matching research items
        """
        try:
            query_vector = self.embedder.encode(query).tolist()

            # Use query_points for newer Qdrant versions
            search_result = self.client.query_points(
                collection_name=QDRANT_COLLECTION,
                query=query_vector,
                limit=limit,
                score_threshold=score_threshold,
            )

            results = []
            for point in search_result.points:
                results.append({
                    "id": point.id,
                    "score": point.score,
                    "question": point.payload.get("question"),
                    "findings": point.payload.get("findings"),
                    "sources": point.payload.get("sources"),
                    "timestamp": point.payload.get("timestamp"),
                })
            
            if results:
                print(f"🔍 Found {len(results)} relevant past research items")
            
            return results

        except AttributeError:
            # Fallback for older Qdrant API
            try:
                search_result = self.client.search(
                    collection_name=QDRANT_COLLECTION,
                    query_vector=query_vector,
                    limit=limit,
                    score_threshold=score_threshold,
                )

                return [
                    {
                        "id": r.id,
                        "score": r.score,
                        "question": r.payload.get("question"),
                        "findings": r.payload.get("findings"),
                        "sources": r.payload.get("sources"),
                        "timestamp": r.payload.get("timestamp"),
                    }
                    for r in search_result
                ]
            except Exception as e:
                print(f"❌ Search error (fallback): {e}")
                return []
                
        except Exception as e:
            print(f"❌ Search error: {e}")
            return []

    def get_all_research(self, limit: int = 100) -> List[Dict]:
        """
        Retrieve all stored research
        
        Args:
            limit: Maximum number of items to retrieve
            
        Returns:
            List of research items
        """
        try:
            results, _ = self.client.scroll(
                collection_name=QDRANT_COLLECTION,
                limit=limit,
                with_payload=True,
                with_vectors=False,
            )

            return [
                {
                    "id": r.id,
                    "question": r.payload.get("question"),
                    "findings": r.payload.get("findings", "")[:200] + "...",
                    "timestamp": r.payload.get("timestamp"),
                    "num_sources": r.payload.get("num_sources", 0),
                }
                for r in results
            ]
        except Exception as e:
            print(f"❌ Error retrieving research: {e}")
            return []

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the memory store"""
        try:
            info = self.client.get_collection(QDRANT_COLLECTION)
            return {
                "total_research_items": info.points_count,
                "vector_size": info.config.params.vectors.size,
                "distance_metric": info.config.params.vectors.distance,
            }
        except Exception as e:
            print(f"❌ Error getting stats: {e}")
            return {
                "total_research_items": 0,
                "vector_size": VECTOR_SIZE,
                "distance_metric": "COSINE",
            }

    def clear_all(self) -> None:
        """Clear all stored research"""
        try:
            self.client.delete_collection(QDRANT_COLLECTION)
            self._initialize_collection()
            print("🗑️ Cleared all research memory")
        except Exception as e:
            print(f"❌ Error clearing memory: {e}")
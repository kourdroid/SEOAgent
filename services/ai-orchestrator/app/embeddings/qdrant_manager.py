import logging
import uuid
from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.http import models
from app.core.config import settings

logger = logging.getLogger(__name__)

class QdrantManager:
    """Manages collections and points within Qdrant vector database."""

    COLLECTION_NAME = "competitor_content"
    
    def __init__(self, dimension: int = 384):
        self.client = QdrantClient(url=settings.QDRANT_URL)
        self.dimension = dimension
        self._ensure_collection_exists()

    def _ensure_collection_exists(self):
        """Creates the collection if it doesn't already exist."""
        try:
            collections = self.client.get_collections().collections
            collection_names = [col.name for col in collections]
            
            if self.COLLECTION_NAME not in collection_names:
                logger.info(f"Creating Qdrant collection: {self.COLLECTION_NAME}")
                self.client.create_collection(
                    collection_name=self.COLLECTION_NAME,
                    vectors_config=models.VectorParams(
                        size=self.dimension,
                        distance=models.Distance.COSINE
                    )
                )
                
                # Create payload index for faster filtering by audit_id and keyword
                self.client.create_payload_index(
                    collection_name=self.COLLECTION_NAME,
                    field_name="audit_id",
                    field_schema=models.PayloadSchemaType.KEYWORD
                )
                self.client.create_payload_index(
                    collection_name=self.COLLECTION_NAME,
                    field_name="keyword",
                    field_schema=models.PayloadSchemaType.KEYWORD
                )
        except Exception as e:
            logger.error(f"Failed to initialize Qdrant collection: {str(e)}")

    def insert_competitor_chunk(self, audit_id: str, keyword: str, url: str, rank: int, text_chunk: str, vector: List[float]) -> str:
        """Inserts a single embedded text chunk into Qdrant. Returns the point ID."""
        point_id = str(uuid.uuid4())
        
        payload = {
            "audit_id": audit_id,
            "keyword": keyword,
            "url": url,
            "rank": rank,
            "text": text_chunk
        }
        
        try:
            self.client.upsert(
                collection_name=self.COLLECTION_NAME,
                points=[
                    models.PointStruct(
                        id=point_id,
                        vector=vector,
                        payload=payload
                    )
                ]
            )
            return point_id
        except Exception as e:
            logger.error(f"Failed to insert point into Qdrant: {str(e)}")
            return ""

    def search_similar_content(self, audit_id: str, keyword: str, query_vector: List[float], limit: int = 5) -> List[Dict[str, Any]]:
        """Searches for semantically similar competitor content for a specific audit and keyword."""
        try:
            results = self.client.search(
                collection_name=self.COLLECTION_NAME,
                query_vector=query_vector,
                query_filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="audit_id",
                            match=models.MatchValue(value=audit_id)
                        ),
                        models.FieldCondition(
                            key="keyword",
                            match=models.MatchValue(value=keyword)
                        )
                    ]
                ),
                limit=limit
            )
            
            return [
                {
                    "score": hit.score,
                    "url": hit.payload.get("url"),
                    "rank": hit.payload.get("rank"),
                    "text": hit.payload.get("text")
                }
                for hit in results if hit.payload
            ]
        except Exception as e:
            logger.error(f"Failed to search Qdrant: {str(e)}")
            return []

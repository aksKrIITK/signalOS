import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class DocumentCreate(BaseModel):
    """Payload schema for uploading and indexing a collateral document."""
    title: str
    source_type: Optional[str] = "text"
    source_url: Optional[str] = None
    content: str
    metadata_json: Optional[Dict[str, Any]] = None


class KnowledgeChunkResponse(BaseModel):
    """API response model for an embedded text passage chunk."""
    id: uuid.UUID
    document_id: uuid.UUID
    content: str
    metadata_json: Dict[str, Any] = {}

    class Config:
        from_attributes = True


class DocumentResponse(BaseModel):
    """API response model representing a knowledge document with embedded chunks."""
    id: uuid.UUID
    organization_id: uuid.UUID
    title: str
    source_type: str
    source_url: Optional[str] = None
    metadata_json: Dict[str, Any] = {}
    chunks: Optional[List[KnowledgeChunkResponse]] = None

    class Config:
        from_attributes = True


class KnowledgeSearchRequest(BaseModel):
    """Payload schema for semantic vector similarity queries."""
    query: str
    top_k: Optional[int] = 5
    metadata_filter: Optional[Dict[str, Any]] = None


class SearchResultItem(BaseModel):
    """Individual retrieved text chunk and similarity score result."""
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    title: str
    content: str
    score: float
    metadata: Dict[str, Any] = {}


class KnowledgeSearchResponse(BaseModel):
    """API response wrapper containing matched knowledge search results."""
    query: str
    results: List[SearchResultItem]

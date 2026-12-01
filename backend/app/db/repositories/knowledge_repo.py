import uuid
from typing import List, Optional, Sequence, Tuple
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.knowledge import Document, KnowledgeChunk
from app.db.repositories.base import BaseRepository


class KnowledgeRepository(BaseRepository[Document]):
    """Repository managing tenant collateral, knowledge documents, and pgvector embeddings."""

    def __init__(self, db: AsyncSession):
        """Initializes KnowledgeRepository with an async database session."""
        super().__init__(Document, db)

    async def get_with_chunks(self, id: uuid.UUID, organization_id: uuid.UUID) -> Optional[Document]:
        """
        Retrieves a document with its chunked vector text passages eager loaded.

        Args:
            id (uuid.UUID): Target document ID.
            organization_id (uuid.UUID): Scoped organization UUID.

        Returns:
            Optional[Document]: Document model with associated chunks.
        """
        query = select(Document).where(
            Document.id == id,
            Document.organization_id == organization_id,
        ).options(selectinload(Document.chunks))
        result = await self.db.execute(query)
        return result.scalars().first()

    async def vector_search(
        self,
        organization_id: uuid.UUID,
        query_embedding: List[float],
        top_k: int = 20,
        metadata_filter: Optional[dict] = None,
    ) -> Sequence[KnowledgeChunk]:
        """
        Executes pgvector cosine distance nearest-neighbor search for relevant knowledge chunks.

        Args:
            organization_id (uuid.UUID): Scoped organization UUID.
            query_embedding (List[float]): Dense vector embedding of the search query.
            top_k (int): Number of nearest neighbors to retrieve. Defaults to 20.
            metadata_filter (Optional[dict]): Additional metadata constraints.

        Returns:
            Sequence[KnowledgeChunk]: Ordered list of most semantically relevant text chunks.
        """
        query = select(KnowledgeChunk).where(
            KnowledgeChunk.organization_id == organization_id
        )
        if query_embedding:
            query = query.order_by(KnowledgeChunk.embedding.cosine_distance(query_embedding))
        query = query.limit(top_k)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def add_chunk(
        self,
        organization_id: uuid.UUID,
        document_id: uuid.UUID,
        content: str,
        embedding: Optional[List[float]] = None,
        metadata_json: Optional[dict] = None,
    ) -> KnowledgeChunk:
        """
        Persists a vectorized text passage chunk for a parent document.

        Args:
            organization_id (uuid.UUID): Tenant organization ID.
            document_id (uuid.UUID): Associated parent document ID.
            content (str): Plain text passage.
            embedding (Optional[List[float]]): 1536-dimensional dense embedding vector.
            metadata_json (Optional[dict]): Structured chunk metadata.

        Returns:
            KnowledgeChunk: Persisted chunk entity.
        """
        chunk = KnowledgeChunk(
            organization_id=organization_id,
            document_id=document_id,
            content=content,
            embedding=embedding,
            metadata_json=metadata_json or {},
        )
        self.db.add(chunk)
        await self.db.flush()
        await self.db.refresh(chunk)
        return chunk

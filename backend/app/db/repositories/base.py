import uuid
from typing import Any, Dict, Generic, List, Optional, Sequence, Type, TypeVar
from sqlalchemy import select, update, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """
    Generic asynchronous CRUD repository pattern base class for SQLAlchemy models.

    Encapsulates standard query operations including scoped multitenant retrieval,
    pagination, dynamic counting, creation, and record mutation.
    """

    def __init__(self, model: Type[ModelType], db: AsyncSession):
        """
        Initializes the repository with target model class and database session.

        Args:
            model (Type[ModelType]): The SQLAlchemy declarative model class.
            db (AsyncSession): Active asynchronous database session.
        """
        self.model = model
        self.db = db

    async def get_by_id(
        self,
        id: uuid.UUID,
        organization_id: Optional[uuid.UUID] = None,
    ) -> Optional[ModelType]:
        """
        Retrieves a single record by its primary key UUID, optionally scoped by organization.

        Args:
            id (uuid.UUID): Target record UUID.
            organization_id (Optional[uuid.UUID]): Tenant organization ID for tenancy isolation.

        Returns:
            Optional[ModelType]: The matched model instance or None if not found.
        """
        query = select(self.model).where(self.model.id == id)
        if organization_id is not None and hasattr(self.model, "organization_id"):
            query = query.where(self.model.organization_id == organization_id)
        result = await self.db.execute(query)
        return result.scalars().first()

    async def list(
        self,
        organization_id: Optional[uuid.UUID] = None,
        skip: int = 0,
        limit: int = 50,
        order_by: Any = None,
    ) -> Sequence[ModelType]:
        """
        Retrieves a paginated collection of records, filtered by tenant organization.

        Args:
            organization_id (Optional[uuid.UUID]): Tenant organization ID for scoping.
            skip (int): Number of records to bypass for offset pagination. Defaults to 0.
            limit (int): Maximum records to return. Defaults to 50.
            order_by (Any): Custom SQLAlchemy order criteria.

        Returns:
            Sequence[ModelType]: Ordered sequence of model instances.
        """
        query = select(self.model)
        if organization_id is not None and hasattr(self.model, "organization_id"):
            query = query.where(self.model.organization_id == organization_id)
        if order_by is not None:
            query = query.order_by(order_by)
        elif hasattr(self.model, "created_at"):
            query = query.order_by(self.model.created_at.desc())
        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def count(self, organization_id: Optional[uuid.UUID] = None) -> int:
        """
        Calculates total record count for the model, optionally filtered by organization.

        Args:
            organization_id (Optional[uuid.UUID]): Optional organization filter.

        Returns:
            int: Total count of matching records.
        """
        query = select(func.count()).select_from(self.model)
        if organization_id is not None and hasattr(self.model, "organization_id"):
            query = query.where(self.model.organization_id == organization_id)
        result = await self.db.execute(query)
        return result.scalar() or 0

    async def create(self, **kwargs: Any) -> ModelType:
        """
        Instantiates, stages, flushes, and refreshes a new model entity.

        Args:
            **kwargs (Any): Field attributes used to instantiate the model.

        Returns:
            ModelType: The persisted model instance with server-generated fields populated.
        """
        instance = self.model(**kwargs)
        self.db.add(instance)
        await self.db.flush()
        await self.db.refresh(instance)
        return instance

    async def update(self, instance: ModelType, **kwargs: Any) -> ModelType:
        """
        Applies attribute updates to an existing model entity and flushes changes.

        Args:
            instance (ModelType): The entity to modify.
            **kwargs (Any): Attribute key-value pairs to set.

        Returns:
            ModelType: The refreshed and updated entity instance.
        """
        for key, value in kwargs.items():
            if hasattr(instance, key) and value is not None:
                setattr(instance, key, value)
        self.db.add(instance)
        await self.db.flush()
        await self.db.refresh(instance)
        return instance

    async def delete(self, instance: ModelType) -> bool:
        """
        Removes an entity record from the database session and flushes.

        Args:
            instance (ModelType): The model instance to delete.

        Returns:
            bool: True upon successful deletion.
        """
        await self.db.delete(instance)
        await self.db.flush()
        return True

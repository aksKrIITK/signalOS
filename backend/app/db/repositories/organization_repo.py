import uuid
from typing import Optional, Sequence
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.organization import Organization
from app.db.models.user import User
from app.db.repositories.base import BaseRepository


class OrganizationRepository(BaseRepository[Organization]):
    """Repository managing tenant organizations."""

    def __init__(self, db: AsyncSession):
        """Initializes OrganizationRepository with an async database session."""
        super().__init__(Organization, db)


class UserRepository(BaseRepository[User]):
    """Repository managing tenant team members, roles, and credential lookups."""

    def __init__(self, db: AsyncSession):
        """Initializes UserRepository with an async database session."""
        super().__init__(User, db)

    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Finds a user by their unique email address.

        Args:
            email (str): Registered user email.

        Returns:
            Optional[User]: Matched user record or None.
        """
        query = select(User).where(User.email == email)
        result = await self.db.execute(query)
        return result.scalars().first()

    async def list_by_org(self, organization_id: uuid.UUID) -> Sequence[User]:
        """
        Lists all users associated with a specific tenant organization.

        Args:
            organization_id (uuid.UUID): Scoped organization UUID.

        Returns:
            Sequence[User]: Chronologically ordered list of organization team members.
        """
        query = select(User).where(User.organization_id == organization_id).order_by(User.created_at.desc())
        result = await self.db.execute(query)
        return result.scalars().all()

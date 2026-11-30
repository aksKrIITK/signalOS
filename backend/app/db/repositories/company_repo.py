import uuid
from typing import Optional, Sequence
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.company import Company
from app.db.models.contact import Contact
from app.db.repositories.base import BaseRepository


class CompanyRepository(BaseRepository[Company]):
    """Repository managing tenant company accounts and identity deduplication."""

    def __init__(self, db: AsyncSession):
        """Initializes CompanyRepository with an async database session."""
        super().__init__(Company, db)

    async def get_by_domain(self, organization_id: uuid.UUID, domain: str) -> Optional[Company]:
        """
        Retrieves a company by its normalized domain name within the tenant organization.

        Args:
            organization_id (uuid.UUID): Tenant organization ID.
            domain (str): Domain string (e.g., 'finflow.io').

        Returns:
            Optional[Company]: Matching company entity with contacts loaded.
        """
        query = select(Company).where(
            Company.organization_id == organization_id,
            Company.domain == domain.lower().strip(),
        ).options(selectinload(Company.contacts))
        result = await self.db.execute(query)
        return result.scalars().first()

    async def get_with_details(self, id: uuid.UUID, organization_id: uuid.UUID) -> Optional[Company]:
        """
        Retrieves full company profile including associated contacts and leads.

        Args:
            id (uuid.UUID): Target company ID.
            organization_id (uuid.UUID): Tenant organization ID.

        Returns:
            Optional[Company]: Company model with eager loaded contacts and leads.
        """
        query = select(Company).where(
            Company.id == id,
            Company.organization_id == organization_id,
        ).options(selectinload(Company.contacts), selectinload(Company.leads))
        result = await self.db.execute(query)
        return result.scalars().first()


class ContactRepository(BaseRepository[Contact]):
    """Repository managing prospect contacts and buyer personas."""

    def __init__(self, db: AsyncSession):
        """Initializes ContactRepository with an async database session."""
        super().__init__(Contact, db)

    async def get_by_email(self, organization_id: uuid.UUID, email: str) -> Optional[Contact]:
        """
        Finds a contact record by email address within the tenant organization.

        Args:
            organization_id (uuid.UUID): Tenant organization ID.
            email (str): Target email address.

        Returns:
            Optional[Contact]: Matching contact entity.
        """
        query = select(Contact).where(
            Contact.organization_id == organization_id,
            Contact.email == email.lower().strip(),
        )
        result = await self.db.execute(query)
        return result.scalars().first()

    async def list_by_company(self, organization_id: uuid.UUID, company_id: uuid.UUID) -> Sequence[Contact]:
        """
        Lists all contacts linked to a specific company account.

        Args:
            organization_id (uuid.UUID): Tenant organization ID.
            company_id (uuid.UUID): Target company ID.

        Returns:
            Sequence[Contact]: Sequence of matched contact records.
        """
        query = select(Contact).where(
            Contact.organization_id == organization_id,
            Contact.company_id == company_id,
        )
        result = await self.db.execute(query)
        return result.scalars().all()

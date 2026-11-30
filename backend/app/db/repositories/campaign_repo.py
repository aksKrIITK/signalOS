import uuid
from typing import Dict, List, Optional, Sequence
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.campaign import Campaign, CampaignLead
from app.db.repositories.base import BaseRepository


class CampaignRepository(BaseRepository[Campaign]):
    """Repository handling campaign persistence, progress aggregation, and lead associations."""

    def __init__(self, db: AsyncSession):
        """Initializes CampaignRepository with an async database session."""
        super().__init__(Campaign, db)

    async def get_with_details(self, id: uuid.UUID, organization_id: uuid.UUID) -> Optional[Campaign]:
        """
        Retrieves a campaign with associated leads and agent runs loaded.

        Args:
            id (uuid.UUID): Target campaign ID.
            organization_id (uuid.UUID): Tenant organization ID.

        Returns:
            Optional[Campaign]: Campaign model with eager loaded relationships.
        """
        query = select(Campaign).where(
            Campaign.id == id,
            Campaign.organization_id == organization_id,
        ).options(
            selectinload(Campaign.campaign_leads).selectinload(CampaignLead.lead),
            selectinload(Campaign.agent_runs),
        )
        result = await self.db.execute(query)
        return result.scalars().first()

    async def get_progress(self, campaign_id: uuid.UUID, organization_id: uuid.UUID) -> Dict[str, int]:
        """
        Calculates execution metrics for campaign leads.

        Args:
            campaign_id (uuid.UUID): Target campaign ID.
            organization_id (uuid.UUID): Tenant organization ID.

        Returns:
            Dict[str, int]: Counts of total, processed, failed, and remaining leads.
        """
        query = select(
            CampaignLead.status,
            func.count(CampaignLead.id)
        ).join(Campaign).where(
            CampaignLead.campaign_id == campaign_id,
            Campaign.organization_id == organization_id,
        ).group_by(CampaignLead.status)
        
        result = await self.db.execute(query)
        status_counts = dict(result.all())
        
        total = sum(status_counts.values())
        processed = sum(v for k, v in status_counts.items() if k in ["COMPLETED", "PROCESSED", "QUALIFIED", "DISQUALIFIED"])
        failed = status_counts.get("FAILED", 0)
        remaining = total - processed - failed
        
        return {
            "total": total,
            "processed": processed,
            "failed": failed,
            "remaining": max(0, remaining),
            "status_breakdown": status_counts,
        }

    async def add_lead_to_campaign(
        self,
        campaign_id: uuid.UUID,
        lead_id: uuid.UUID,
        status: str = "NEW",
    ) -> CampaignLead:
        """
        Associates a lead with a campaign if not already linked.

        Args:
            campaign_id (uuid.UUID): Target campaign ID.
            lead_id (uuid.UUID): Target lead ID.
            status (str): Initial lifecycle status in campaign. Defaults to 'NEW'.

        Returns:
            CampaignLead: Newly created or existing association model.
        """
        existing = await self.get_campaign_lead(campaign_id, lead_id)
        if existing:
            return existing
        cl = CampaignLead(campaign_id=campaign_id, lead_id=lead_id, status=status)
        self.db.add(cl)
        await self.db.flush()
        await self.db.refresh(cl)
        return cl

    async def get_campaign_lead(
        self,
        campaign_id: uuid.UUID,
        lead_id: uuid.UUID,
    ) -> Optional[CampaignLead]:
        """
        Retrieves a campaign-lead association by composite key.

        Args:
            campaign_id (uuid.UUID): Target campaign ID.
            lead_id (uuid.UUID): Target lead ID.

        Returns:
            Optional[CampaignLead]: Matching association if present.
        """
        query = select(CampaignLead).where(
            and_(
                CampaignLead.campaign_id == campaign_id,
                CampaignLead.lead_id == lead_id,
            )
        )
        result = await self.db.execute(query)
        return result.scalars().first()

    async def get_unprocessed_batch(
        self,
        campaign_id: uuid.UUID,
        batch_size: int = 50,
        last_id: Optional[uuid.UUID] = None,
    ) -> Sequence[CampaignLead]:
        """
        Fetches an unprocessed batch of campaign leads for worker execution.

        Args:
            campaign_id (uuid.UUID): Target campaign ID.
            batch_size (int): Maximum records to fetch. Defaults to 50.
            last_id (Optional[uuid.UUID]): Cursor for keyset pagination.

        Returns:
            Sequence[CampaignLead]: Batch of unprocessed campaign leads.
        """
        query = select(CampaignLead).where(
            CampaignLead.campaign_id == campaign_id,
            CampaignLead.status.in_(["NEW", "QUEUED"]),
        ).options(
            selectinload(CampaignLead.lead)
        )
        if last_id:
            query = query.where(CampaignLead.id > last_id)
        query = query.order_by(CampaignLead.created_at.asc()).limit(batch_size)
        result = await self.db.execute(query)
        return result.scalars().all()

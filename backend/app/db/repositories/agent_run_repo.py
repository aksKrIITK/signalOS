import uuid
from typing import Optional, Sequence
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.agent_run import AgentRun, ToolCall
from app.db.repositories.base import BaseRepository


class AgentRunRepository(BaseRepository[AgentRun]):
    """Repository managing autonomous agent execution runs and associated telemetry logs."""

    def __init__(self, db: AsyncSession):
        """Initializes AgentRunRepository with an async database session."""
        super().__init__(AgentRun, db)

    async def get_with_tools(self, id: uuid.UUID, organization_id: Optional[uuid.UUID] = None) -> Optional[AgentRun]:
        """
        Retrieves an agent run eager-loading its associated sequential tool calls.

        Args:
            id (uuid.UUID): Target agent run UUID.
            organization_id (Optional[uuid.UUID]): Scoped organization UUID.

        Returns:
            Optional[AgentRun]: Agent run entity with tool_calls relationship loaded.
        """
        query = select(AgentRun).where(AgentRun.id == id).options(
            selectinload(AgentRun.tool_calls)
        )
        if organization_id:
            query = query.where(AgentRun.organization_id == organization_id)
        result = await self.db.execute(query)
        return result.scalars().first()

    async def list_runs(
        self,
        organization_id: uuid.UUID,
        campaign_id: Optional[uuid.UUID] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Sequence[AgentRun]:
        """
        Lists agent runs for an organization with optional filtering by campaign and status.

        Args:
            organization_id (uuid.UUID): Scoped organization UUID.
            campaign_id (Optional[uuid.UUID]): Filter by associated campaign.
            status (Optional[str]): Filter by run status (e.g., 'WAITING_APPROVAL').
            skip (int): Pagination offset. Defaults to 0.
            limit (int): Pagination limit. Defaults to 50.

        Returns:
            Sequence[AgentRun]: Sequence of matching AgentRun records.
        """
        query = select(AgentRun).where(AgentRun.organization_id == organization_id)
        if campaign_id:
            query = query.where(AgentRun.campaign_id == campaign_id)
        if status:
            query = query.where(AgentRun.status == status)
        query = query.order_by(AgentRun.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()


class ToolCallRepository(BaseRepository[ToolCall]):
    """Repository managing sequential tool invocation audit logs for agent executions."""

    def __init__(self, db: AsyncSession):
        """Initializes ToolCallRepository with an async database session."""
        super().__init__(ToolCall, db)

    async def list_by_run(self, agent_run_id: uuid.UUID) -> Sequence[ToolCall]:
        """
        Retrieves chronological list of tool calls for a specific agent execution run.

        Args:
            agent_run_id (uuid.UUID): Agent run UUID.

        Returns:
            Sequence[ToolCall]: Ordered sequence of tool calls.
        """
        query = select(ToolCall).where(ToolCall.agent_run_id == agent_run_id).order_by(ToolCall.created_at.asc())
        result = await self.db.execute(query)
        return result.scalars().all()

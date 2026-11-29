import uuid
from typing import Any, Dict, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.action import ActionExecution
from app.db.models.audit_log import AuditLog
from app.db.repositories.base import BaseRepository


class ActionExecutionRepository(BaseRepository[ActionExecution]):
    """Repository handling persistence and lookup of side-effect execution records with idempotency tracking."""

    def __init__(self, db: AsyncSession):
        """Initializes ActionExecutionRepository with an async database session."""
        super().__init__(ActionExecution, db)

    async def get_by_idempotency_key(self, idempotency_key: str) -> Optional[ActionExecution]:
        """
        Retrieves an action execution record by its unique idempotency key.

        Args:
            idempotency_key (str): Unique compound key (e.g., 'campaign:lead:action_type').

        Returns:
            Optional[ActionExecution]: Matching execution record if found.
        """
        query = select(ActionExecution).where(ActionExecution.idempotency_key == idempotency_key)
        result = await self.db.execute(query)
        return result.scalars().first()

    async def record_execution(
        self,
        organization_id: uuid.UUID,
        idempotency_key: str,
        action_type: str,
        payload: Dict[str, Any],
        status: str = "COMPLETED",
        result: Optional[Dict[str, Any]] = None,
        target_resource_id: Optional[str] = None,
        error: Optional[str] = None,
    ) -> ActionExecution:
        """
        Records a newly executed action event to prevent duplicate side effects.

        Args:
            organization_id (uuid.UUID): Tenant organization ID.
            idempotency_key (str): Idempotency key ensuring single execution.
            action_type (str): Type of side effect (e.g., 'send_email').
            payload (Dict[str, Any]): Action inputs.
            status (str): Execution status ('PENDING', 'COMPLETED', 'FAILED').
            result (Optional[Dict[str, Any]]): Result returned by external service.
            target_resource_id (Optional[str]): Affected lead or entity ID.
            error (Optional[str]): Error message if execution encountered an error.

        Returns:
            ActionExecution: Staged and refreshed database model.
        """
        action = ActionExecution(
            organization_id=organization_id,
            idempotency_key=idempotency_key,
            action_type=action_type,
            payload=payload,
            status=status,
            result=result or {},
            target_resource_id=target_resource_id,
            error=error,
        )
        self.db.add(action)
        await self.db.flush()
        await self.db.refresh(action)
        return action


class AuditLogRepository(BaseRepository[AuditLog]):
    """Repository managing tenant audit logs for security, compliance, and action tracking."""

    def __init__(self, db: AsyncSession):
        """Initializes AuditLogRepository with an async database session."""
        super().__init__(AuditLog, db)

    async def log_action(
        self,
        organization_id: uuid.UUID,
        action: str,
        resource_type: str,
        user_id: Optional[uuid.UUID] = None,
        resource_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        """
        Appends an immutable audit log entry for user or agent operations.

        Args:
            organization_id (uuid.UUID): Scoped organization UUID.
            action (str): Identifier of the action (e.g., 'CAMPAIGN_CREATED').
            resource_type (str): Entity kind ('campaign', 'lead', 'agent_run').
            user_id (Optional[uuid.UUID]): Performing user ID or None for system/agent.
            resource_id (Optional[str]): ID of the impacted resource.
            metadata (Optional[Dict[str, Any]]): Contextual key-value details.
            ip_address (Optional[str]): Originating client IP if applicable.

        Returns:
            AuditLog: Stored and flushed audit record.
        """
        audit = AuditLog(
            organization_id=organization_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata_json=metadata or {},
            ip_address=ip_address,
        )
        self.db.add(audit)
        await self.db.flush()
        return audit

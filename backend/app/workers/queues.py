import asyncio
import json
import uuid
from typing import Any, Callable, Dict, Optional
import redis.asyncio as redis
from app.core.config import settings
from app.core.logging import logger


class QueueManager:
    """
    Asynchronous Redis job queue and pub/sub event bus manager.

    Coordinates background job scheduling, task queues, job status caching,
    and Server-Sent Events (SSE) telemetry broadcasts.
    """

    def __init__(self):
        """Initializes QueueManager with lazy-loaded Redis connection client."""
        self._redis: Optional[redis.Redis] = None

    async def get_redis(self) -> redis.Redis:
        """
        Retrieves or establishes the asynchronous Redis connection client.

        Returns:
            Optional[redis.Redis]: Active Redis client or None if connection fails.
        """
        if self._redis is None:
            try:
                self._redis = redis.from_url(
                    settings.REDIS_URL,
                    decode_responses=True,
                    socket_connect_timeout=3,
                )
            except Exception as e:
                logger.warning("redis_connection_failed_using_mock", error=str(e))
                self._redis = None
        return self._redis

    async def enqueue(self, queue_name: str, payload: Dict[str, Any], job_id: Optional[str] = None) -> str:
        """
        Pushes a task payload onto the specified FIFO job queue.

        Args:
            queue_name (str): Destination queue identifier.
            payload (Dict[str, Any]): Job argument data dictionary.
            job_id (Optional[str]): Custom or generated job UUID string.

        Returns:
            str: Unique job ID tracking the queued task.
        """
        job_id = job_id or str(uuid.uuid4())
        message = json.dumps({"job_id": job_id, "payload": payload, "attempts": 0})
        
        r = await self.get_redis()
        if r:
            try:
                await r.rpush(f"queue:{queue_name}", message)
                await r.set(f"job:{job_id}:status", "QUEUED", ex=86400)
            except Exception as e:
                logger.warning("redis_enqueue_fallback", error=str(e))
        return job_id

    async def dequeue(self, queue_name: str, timeout_seconds: int = 2) -> Optional[Dict[str, Any]]:
        """
        Blocks and pops the next pending job from the front of the queue.

        Args:
            queue_name (str): Queue to pop from.
            timeout_seconds (int): Maximum seconds to block waiting for tasks. Defaults to 2.

        Returns:
            Optional[Dict[str, Any]]: Deserialized job payload or None if timeout expired.
        """
        r = await self.get_redis()
        if not r:
            return None
        try:
            item = await r.blpop(f"queue:{queue_name}", timeout=timeout_seconds)
            if item:
                _, data = item
                return json.loads(data)
        except Exception as e:
            logger.warning("redis_dequeue_error", error=str(e))
        return None

    async def set_job_status(self, job_id: str, status: str, result: Optional[Dict[str, Any]] = None) -> None:
        """
        Updates the cached execution status and output of a background job.

        Args:
            job_id (str): Target job UUID.
            status (str): Current status ('QUEUED', 'PROCESSING', 'COMPLETED', 'FAILED').
            result (Optional[Dict[str, Any]]): Resulting output dictionary.
        """
        r = await self.get_redis()
        if r:
            try:
                await r.set(f"job:{job_id}:status", status, ex=86400)
                if result:
                    await r.set(f"job:{job_id}:result", json.dumps(result), ex=86400)
            except Exception:
                pass

    async def publish_event(self, channel: str, event_type: str, data: Dict[str, Any]) -> None:
        """
        Publishes a real-time event to a Redis pub/sub channel.

        Args:
            channel (str): Pub/Sub channel name (e.g. 'stream:run:{id}').
            event_type (str): Event name identifier.
            data (Dict[str, Any]): Structured payload.
        """
        r = await self.get_redis()
        if r:
            try:
                payload = json.dumps({"event": event_type, "data": data})
                await r.publish(channel, payload)
            except Exception:
                pass


queue_manager = QueueManager()

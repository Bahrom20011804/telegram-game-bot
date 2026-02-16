"""Scheduler for game timers and delayed tasks."""

import asyncio
from typing import Callable, Optional, Dict, Any
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class Scheduler:
    """Simple scheduler for game phase timers and delayed tasks."""

    def __init__(self):
        """Initialize scheduler."""
        self.tasks: Dict[str, asyncio.Task] = {}

    async def schedule(
        self,
        task_id: str,
        callback: Callable,
        delay: float,
        *args,
        **kwargs
    ) -> asyncio.Task:
        """
        Schedule a task to run after delay.
        
        Args:
            task_id: Unique task identifier
            callback: Async function to call
            delay: Delay in seconds
            *args, **kwargs: Arguments to pass to callback
        
        Returns:
            asyncio.Task
        """
        # Cancel existing task with same ID
        await self.cancel(task_id)
        
        async def _delayed_task():
            try:
                await asyncio.sleep(delay)
                await callback(*args, **kwargs)
            except asyncio.CancelledError:
                logger.debug(f"Task {task_id} was cancelled")
            except Exception as e:
                logger.error(f"Error in scheduled task {task_id}: {e}", exc_info=True)
            finally:
                self.tasks.pop(task_id, None)
        
        task = asyncio.create_task(_delayed_task())
        self.tasks[task_id] = task
        
        logger.debug(f"Scheduled task {task_id} with delay {delay}s")
        return task

    async def cancel(self, task_id: str) -> bool:
        """Cancel a scheduled task."""
        task = self.tasks.get(task_id)
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            logger.debug(f"Cancelled task {task_id}")
            return True
        return False

    async def cancel_all(self):
        """Cancel all scheduled tasks."""
        for task_id in list(self.tasks.keys()):
            await self.cancel(task_id)

    def get_task(self, task_id: str) -> Optional[asyncio.Task]:
        """Get a scheduled task by ID."""
        return self.tasks.get(task_id)


# Global scheduler instance
scheduler = Scheduler()

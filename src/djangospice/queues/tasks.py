import logging
from typing import Any

from celery import shared_task

from djangospice.core.serializer import serialize

from .execution import Execution
from .trackable import TrackableTask

logger = logging.getLogger(__name__)


@shared_task(bind=True, base=TrackableTask)
def execute_job(self, job_path: str, payload: dict[str, Any]) -> None:

    task_id = self.request.id

    try:
        execution = Execution.construct(
            job_path=job_path,
            payload=payload,
        )
        
        result = execution.execute(task=self)

        return serialize(result)

    except Exception:
        logger.exception("[%s] Failed to reconstruct job execution context.", task_id)
        raise

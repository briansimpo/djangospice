
from __future__ import annotations

from typing import Any
from celery import Task

from djangospice.socket.broadcast import Broadcast

from .enums import JobStatus
from .queueable import Queueable


class JobReporter:
    """
    Coordinates job lifecycle state and realtime broadcasting.
    """

    def __init__(self, task: Task = None) -> None:
        self.task = task

    def publish(self, job: Queueable, event: str, **extra: Any ) -> None:
        data = {
            **job.to_status(),
            **extra,
        }

        if self.task:
            self.task.update_state(
                state=job.status.upper(),
                meta=data,
            )

        Broadcast.event(
            event=event,
            user=job.user_id,
            data=data
        )

    def queued(self, job: Queueable) -> None:
        job.status = JobStatus.QUEUED

        self.publish(job, "job_queued")

    def started(self, job: Queueable) -> None:
        job.status = JobStatus.STARTED

        self.publish(job, "job_started")

    def progress(self, job: Queueable, current: int, total: int, message: str = "", **extra: Any) -> None:
        job.current = current
        job.total = total
        job.status = JobStatus.RUNNING

        self.publish(
            job,
            "job_progressed",
            message=message,
            extra=extra,
        )

    def retrying(self, job: Queueable, exception: Exception, countdown: int = 0) -> None:
        job.status = JobStatus.RETRYING

        self.publish(
            job,
            "job_retrying",
            error=str(exception),
            countdown=countdown,
        )

    def completed(self, job: Queueable, job_result=None) -> None:
        job.current = job.total
        job.status = JobStatus.SUCCESS

        result = job_result.result if job_result else None

        self.publish(
            job,
            "job_completed",
            result=result,
        )

    def failed(self, job: Queueable, exception: Exception) -> None:
        job.status = JobStatus.FAILURE

        self.publish(
            job,
            "job_failed",
            error=str(exception),
        )

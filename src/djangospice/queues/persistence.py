from __future__ import annotations

import traceback as traceback_module

from typing import Any

from django.db import  transaction
from django.db.models import QuerySet
from django.utils import timezone

from .exceptions import IdempotencyConflict
from .enums import JobStatus



class JobPersistence:
    
    """
    Central service for managing JobExecution records.

    All job execution persistence should go through this service.
    """

    TERMINAL_STATUSES = {
        JobStatus.PENDING,
        JobStatus.SUCCESS,
        JobStatus.FAILURE,
        JobStatus.CANCELLED,
        JobStatus.DISPATCH_FAILED,
    }

    TRANSITIONS = {
        JobStatus.PENDING: {
            JobStatus.STARTED,
            JobStatus.CANCELLING,
            JobStatus.CANCELLED,
            JobStatus.DISPATCH_FAILED,
        },
        JobStatus.STARTED: {
            JobStatus.PROGRESS,
            JobStatus.RETRY,
            JobStatus.SUCCESS,
            JobStatus.FAILURE,
            JobStatus.CANCELLING,
            JobStatus.CANCELLED,
        },
        JobStatus.PROGRESS: {
            JobStatus.RETRY,
            JobStatus.SUCCESS,
            JobStatus.FAILURE,
            JobStatus.CANCELLING,
            JobStatus.CANCELLED,
        },
        JobStatus.RETRY: {
            JobStatus.PENDING,
            JobStatus.CANCELLING,
            JobStatus.CANCELLED,
        },
        JobStatus.CANCELLING: {
            JobStatus.CANCELLED,
            JobStatus.FAILURE,
        },
    }

    @classmethod
    def create(cls, **data: Any):
        from .models import JobExecution
        return JobExecution.objects.create(**data)

    @classmethod
    def get(cls, execution_id: Any):
        from .models import JobExecution
        return JobExecution.objects.get(pk=execution_id)

    @classmethod
    def find(cls, **filters: Any):
        from .models import JobExecution
        return JobExecution.objects.filter(**filters).first()

    @classmethod
    def list(cls, **filters: Any) -> QuerySet:
        from .models import JobExecution
        return JobExecution.objects.filter(**filters)


    @classmethod
    def get_or_create(
        cls,
        *,
        job_id,
        job_name: str,
        job_path: str,
        fingerprint: str,
        status: str = JobStatus.PENDING,
        scope: str | None = None,
        key: str | None = None,
    ):
        from .models import JobExecution

        defaults = {
            "id": job_id,
            "job_name": job_name,
            "job_path": job_path,
            "fingerprint": fingerprint,
            "status": status,
        }

        if not key:
            return cls.create(**defaults), True

        if not scope:
            raise ValueError(
                "An idempotency scope is required when a key is provided."
            )

        execution, created = JobExecution.objects.get_or_create(
            scope=scope,
            key=key,
            defaults=defaults,
        )

        if not created and execution.fingerprint != fingerprint:
            raise IdempotencyConflict(
                "The idempotency key has already been "
                "used with a different job payload."
            )

        return execution, created


    @classmethod
    def update(cls, execution_id: Any, **data: Any):
        from .models import JobExecution
        allowed = {
            "job_name",
            "job_path",
            "error",
            "traceback",
            "fingerprint",
            "cancelled",
        }

        invalid = set(data) - allowed

        if invalid:
            raise ValueError(
                f"Fields cannot be updated directly: {', '.join(sorted(invalid))}"
            )

        with transaction.atomic():
            execution = JobExecution.objects.select_for_update().get(
                pk=execution_id
            )

            for field, value in data.items():
                setattr(execution, field, value)

            if data:
                execution.save(update_fields=[*data])

            return execution

    @classmethod
    def transition(cls, execution_id: Any, status: str, **data: Any):
        from .models import JobExecution
        with transaction.atomic():
            execution = JobExecution.objects.select_for_update().get(
                pk=execution_id
            )

            if execution.status == status:
                return execution

            allowed = cls.TRANSITIONS.get(execution.status, set())

            if status not in allowed:
                raise ValueError(
                    f"Invalid job transition: "
                    f"{execution.status} -> {status}"
                )

            execution.status = status

            for field, value in data.items():
                setattr(execution, field, value)

            now = timezone.now()

            if status == JobStatus.STARTED:
                execution.started_at = now

            if status in cls.TERMINAL_STATUSES:
                execution.finished_at = now

            execution.save()

            return execution

    @classmethod
    def start(cls, execution_id: Any):
        return cls.transition(
            execution_id,
            JobStatus.STARTED,
        )

    @classmethod
    def progress(cls, execution_id: Any):
        return cls.transition(
            execution_id,
            JobStatus.PROGRESS,
        )

    @classmethod
    def retry(cls, execution_id: Any, exception: Exception):
        return cls.transition(
            execution_id,
            JobStatus.RETRY,
            error=str(exception),
            traceback="".join(
                traceback_module.format_exception(exception)
            ),
        )

    @classmethod
    def pending(cls, execution_id: Any):
        return cls.transition(
            execution_id,
            JobStatus.PENDING,
        )

    @classmethod
    def complete(cls, execution_id: Any):
        return cls.transition(
            execution_id,
            JobStatus.SUCCESS,
            error="",
            traceback="",
        )

    @classmethod
    def fail(cls, execution_id, exception: Exception, traceback: str | None = None):
        if traceback is None:
            traceback = "".join(
                traceback_module.format_exception(exception)
            )
        return cls.transition(
            execution_id=execution_id,
            status=JobStatus.FAILURE,
            error=str(exception),
            traceback=traceback,
        )

    @classmethod
    def cancelling(cls, execution_id: Any):
        from .models import JobExecution
        with transaction.atomic():
            execution = JobExecution.objects.select_for_update().get(
                pk=execution_id
            )

            if execution.status in cls.TERMINAL_STATUSES:
                return execution

            execution.cancelled = True

            if execution.status == JobStatus.PENDING:
                execution.status = JobStatus.CANCELLED
                execution.finished_at = timezone.now()
            else:
                execution.status = JobStatus.CANCELLING

            execution.save(
                update_fields=[
                    "cancelled",
                    "status",
                    "finished_at",
                ]
            )

            return execution

    @classmethod
    def cancelled(cls, execution_id: Any):
        return cls.transition(
            execution_id,
            JobStatus.CANCELLED,
        )

    @classmethod
    def dispatch_failed(cls, execution_id: Any, exception: Exception):
        return cls.transition(
            execution_id,
            JobStatus.DISPATCH_FAILED,
            error=str(exception),
            traceback="".join(
                traceback_module.format_exception(exception)
            ),
        )

    @classmethod
    def cancelled(cls, *, execution_id: str) -> bool:
        """Check whether cancellation has been requested for an execution."""

        execution = cls.find(pk=execution_id)

        return bool(
            execution and execution.cancelled
        )

from django.db import transaction

from djangospice.core.resolvers import get_instance_path

from .idempotency import idempotency_hash
from .celery import CeleryAdapter
from .enums import JobStatus
from .handle import JobHandle
from .options import DispatchOptions
from .queueable import Queueable
from .persistence import JobPersistence


class JobDispatcher:

    @classmethod
    def dispatch(cls, job: Queueable, options: DispatchOptions | None = None) -> JobHandle:

        if not isinstance(job, Queueable):
            raise TypeError("Only Queueable instances can be dispatched.")

        options = options or DispatchOptions()

        job_id = str(job.id)

        job_path = get_instance_path(job)
        payload = job.to_dict()

        fingerprint = idempotency_hash(job_path, payload)

        with transaction.atomic():

            _, is_new = JobPersistence.get_or_create(
                job_id=job_id,
                job_name=job.identifier,
                job_path=job_path, 
                fingerprint=fingerprint, 
                status=JobStatus.PENDING,
                scope=job.scope,
                key=job.key,
            )

            if not is_new:
                return JobHandle(job_id=job_id)

            job.status = JobStatus.PENDING

            payload = job.to_dict()

            CeleryAdapter().dispatch(
                job=job,
                job_path=job_path,
                payload=payload,
                options=options,
            )

        return JobHandle(job_id=job_id)
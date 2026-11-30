# djangospice/jobs/celery.py

from functools import partial

from django.db import transaction
from djangospice.core.resolvers import get_instance_path

from .queueable import Queueable
from .tasks import execute_job


class CeleryAdapter:

    def dispatch(self, job: Queueable) -> None:

        job_path = get_instance_path(job)
        payload = job.to_dict()

        transaction.on_commit(
            partial(
                execute_job.apply_async,
                args=(job_path, payload),
                task_id=job.id,
            )
        )
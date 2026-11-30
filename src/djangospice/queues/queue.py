from .dispatcher import JobDispatcher
from .handle import JobHandle
from .options import DispatchOptions
from .queueable import Queueable


class Queue:

    @classmethod
    def push(cls, job: Queueable, queue: str | None = None, priority: int | None = None, countdown: int | None = None) -> JobHandle:

        options = DispatchOptions(
            queue=queue, 
            priority=priority, 
            countdown=countdown
        )

        return JobDispatcher.dispatch(job=job, options=options)


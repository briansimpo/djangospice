from .dispatcher import JobDispatcher
from .handle import JobHandle
from .queueable import Queueable


class Queue:

    @classmethod
    def push(cls, job: Queueable) -> JobHandle:
        return JobDispatcher.dispatch(job)


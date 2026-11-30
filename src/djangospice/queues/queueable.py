from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, ClassVar
import uuid

from djangospice.core.serializable import Serializable
from djangospice.core.resolvers import get_app_label

from .enums import JobStatus


@dataclass(kw_only=True)
class Queueable(Serializable):
    """Base executable execution unit."""

    _id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    retry_on: ClassVar[tuple[type[Exception], ...]] = (Exception,)
    max_retries: ClassVar[int] = 3
    retry_backoff: ClassVar[int] = 60
    retry_jitter: ClassVar[int] = 1
    time_limit: ClassVar[int] = 60
    soft_time_limit: ClassVar[int] = 60

    key: str | None = None
    user_id: Any | None = None
    status: str = JobStatus.PENDING
    current: int = 0
    total: int = 0
   

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        explicit_name = cls.__dict__.get("name")
        if not explicit_name:
            app_label = get_app_label(cls.__module__)
            cls.name = f"{app_label}.{cls.__name__}"
        else:
            cls.name = explicit_name

    @property
    def id(self) -> str | None:
        """Read-only access to the job execution identifier."""
        return self._id

    @property
    def scope(self) -> str:
        return self.name

    @property
    def percent(self) -> float:
        """Real-time progress percentage."""
        if not self.total:
            return 0.0
        return round((self.current / self.total) * 100, 2)

    def handle(self) -> Any:
        raise NotImplementedError("Jobs must implement their own handle() method.")

    def on_failure(self, exception: Exception) -> None:
        """Called after the job exhausts its retry policy."""

    def on_cancel(self) -> None:
        """Called when cooperative cancellation is detected."""

    def to_status(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "status": str(self.status),
            "current": self.current,
            "total": self.total,
            "percent": self.percent,
        }

    
    def check_cancelled(self) -> None:
        """Raise JobCancelled when cancellation has been requested."""
        
        from .exceptions import JobCancelled
        from .persistence import JobPersistence

        job_id = getattr(self, "id", None)

        if not job_id:
            return

        cancelled = JobPersistence.cancelled(execution_id=job_id)

        if cancelled:
            raise JobCancelled(f"Job {job_id} has been cancelled.")


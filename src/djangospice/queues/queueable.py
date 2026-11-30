import uuid

from dataclasses import dataclass, field
from typing import Any, ClassVar

from django.apps import apps

from djangospice.core.serializable import Serializable

from .enums import JobStatus


@dataclass(kw_only=True)
class Queueable(Serializable):
    """Base executable execution unit."""

    _id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: ClassVar[str | None] = None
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

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)

    @classmethod
    def get_name(cls) -> str:
        """
        Return the canonical queueable name.

        Explicit names take precedence over automatic resolution.
        """

        explicit_name = cls.__dict__.get("name")

        if explicit_name:
            return explicit_name

        app_config = apps.get_containing_app_config(cls.__module__)

        if app_config is not None:
            app_label = app_config.label
        else:
            # Fallback for modules outside registered Django apps.
            app_label = cls.__module__.split(".", 1)[0]

        return f"{app_label}.{cls.__name__}"

    @property
    def alias(self) -> str:
        return self.__class__.get_name()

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

        is_cancelled = JobPersistence.is_cancelled(execution_id=job_id)

        if is_cancelled:
            raise JobCancelled(f"Job {job_id} has been cancelled.")


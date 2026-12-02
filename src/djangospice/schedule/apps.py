import logging

from djangospice.package import AppConfig

logger = logging.getLogger(__name__)


class ScheduleConfig(AppConfig):
    name = "djangospice.schedule"

    def ready(self):
        """
        Initialize Djangospice Scheduler after Django loads applications.
        """

        from .runtime import initialize_scheduler

        try:
            initialize_scheduler()

        except Exception:
            logger.exception(
                "Failed to initialize Djangospice Scheduler."
            )
            raise

        self._register_celery_beat()

        logger.info("Djangospice Scheduler initialized.")

    @staticmethod
    def _register_celery_beat():
        """
        Register the scheduler heartbeat with Celery Beat.
        """

        interval = 60

        from .celery import register_scheduler_beat

        register_scheduler_beat(interval=interval)

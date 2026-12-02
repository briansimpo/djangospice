import logging

from django.conf import settings

from djangospice.package import AppConfig

logger = logging.getLogger(__name__)


class ScheduleConfig(AppConfig):
    name = "djangospice.schedule"

    def ready(self):
        
        from .runtime import initialize_scheduler

        try:
            initialize_scheduler()
            self._register_celery_beat()

        except Exception:
            logger.exception(
                "Failed to initialize Djangospice Scheduler."
            )
            raise

        logger.info("Djangospice Scheduler initialized.")

    @staticmethod
    def _register_celery_beat():
        from .celery.beat import register_scheduler_beat

        interval = getattr(
            settings,
            "DJANGOSPICE_SCHEDULER_INTERVAL",
            60,
        )

        queue = getattr(
            settings,
            "DJANGOSPICE_SCHEDULER_QUEUE",
            "celery",
        )

        register_scheduler_beat(
            interval=interval,
            queue=queue,
        )
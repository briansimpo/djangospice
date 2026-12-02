import logging

from djangospice.package import AppConfig

logger = logging.getLogger(__name__)


class ScheduleConfig(AppConfig):
    name = "djangospice.schedule"

    def ready(self):
        
        from .runtime import initialize_scheduler
        from .celery.beat import register_scheduler_beat

        try:
            initialize_scheduler()
            register_scheduler_beat()
        except Exception:
            logger.exception("Failed to initialize Djangospice Scheduler.")
            raise

        logger.info("Djangospice Scheduler initialized.")
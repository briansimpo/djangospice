from djangospice.package import AppConfig


class ScheduleConfig(AppConfig):
    name = "djangospice.schedule"

    def ready(self) -> None:
        from .discovery import ScheduleDiscovery

        ScheduleDiscovery().discover()

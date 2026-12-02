import logging

from djangospice.queues.queueable import Queueable

from .enums import DeliveryStatus
from .models import Notification
from .services import DeliveryService


logger = logging.getLogger(__name__)


class DeliverNotification(Queueable):
    """
    Orchestrates delivery of a notification through its channels.
    """

    def __init__(self, notification: Notification):
        super().__init__()
        self.notification = notification

    def handle(self) -> None:

        service = DeliveryService()

        failures = []

        for delivery in self.notification.deliveries.all():

            if service.deliver(delivery):
                continue

            if delivery.status in (DeliveryStatus.PENDING, DeliveryStatus.FAILED):
                failures.append(delivery.channel)

        if failures:
            raise RuntimeError(
                f"Notification {self.notification.pk} has failed "
                f"deliveries: {', '.join(failures)}"
            )

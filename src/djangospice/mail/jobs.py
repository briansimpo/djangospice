from djangospice.queues.queueable import Queueable
from djangospice.queues.mixins import ShouldQueue

from .message import MailMessage


class SendMail(Queueable, ShouldQueue):
    """
    Queueable email delivery job.
    """

    def __init__(self, message: MailMessage, *, user_id: str | None = None ):
        super().__init__(user_id=user_id)
        self.message = message

    def handle(self):
        """
        Reconstruct and send the email.
        """
        return self.message.send()

    
from djangospice.notification import Notification
from djangospice.notification import Channel
from djangospice.notification import DatabaseMessage, MailMessage
from djangospice.queue import ShouldQueue
 

class ${class_name}(Notification, ShouldQueue):

    def channels(self, user) -> tuple[Channel, ...]:
        """
        Define the default delivery channels for this notification.
        """
        return (
            Channel.MAIL,
        )


    def to_database(self, user) -> DatabaseMessage:
        """
        Build a database message for in-app notification.
        """
        return (
            DatabaseMessage()
            .with_title("New Notification")
            .with_body("You have receieved a new notification")
        )


    def to_mail(self, user) -> MailMessage | None:
        """Build a mail message for email notification."""
        return (
            MailMessage()
            .to(user)
            .subject("New Notification")
            .text("You have recieved a new notification")
        )
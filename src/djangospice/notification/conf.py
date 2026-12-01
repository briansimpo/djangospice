from .enums import Channel
from .channels import (
    DiscordChannel, 
    MailChannel,
    PushChannel,
    SlackChannel,
    SMSChannel,
    TelegramChannel, 
    WhatsAppChannel
)


NOTIFICATION_CHANNELS = {
    Channel.DISCORD: DiscordChannel,
    Channel.MAIL: MailChannel,
    Channel.PUSH: PushChannel,
    Channel.SLACK: SlackChannel,
    Channel.SMS: SMSChannel,
    Channel.TELEGRAM: TelegramChannel,
    Channel.WHATSAPP: WhatsAppChannel
}

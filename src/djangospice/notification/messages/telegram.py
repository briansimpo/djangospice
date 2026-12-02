
from typing import Any

from .base import Message


class TelegramMessage(Message):

    def __init__(
        self,
        *,
        text: str = "",
        parse_mode: str | None = "HTML",
        disable_notification: bool = False,
        disable_web_page_preview: bool = False,
        reply_markup: dict[str, Any] | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self._text = text
        self._parse_mode = parse_mode
        self._disable_notification = disable_notification
        self._disable_web_page_preview = disable_web_page_preview
        self._reply_markup = reply_markup

    def with_text(self, value: str):
        self._text = value
        return self

    def with_parse_mode(self, value: str | None):
        self._parse_mode = value
        return self

    def with_silent(self, enabled: bool = True):
        self._disable_notification = enabled
        return self

    def with_disabled_preview(self, enabled: bool = True):
        self._disable_web_page_preview = enabled
        return self

    def with_reply_markup(self, value: dict):
        self._reply_markup = value
        return self

    @property
    def text(self):
        return self._text

    @property
    def parse_mode(self):
        return self._parse_mode

    @property
    def disable_notification(self):
        return self._disable_notification

    @property
    def disable_web_page_preview(self):
        return self._disable_web_page_preview

    @property
    def reply_markup(self):
        return self._reply_markup

    def to_payload(self):
        return {
            **super().to_payload(),
            "text": self.text,
            "parse_mode": self.parse_mode,
            "disable_notification": self.disable_notification,
            "disable_web_page_preview": self.disable_web_page_preview,
            "reply_markup": self.reply_markup,
        }

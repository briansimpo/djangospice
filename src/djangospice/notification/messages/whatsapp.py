
from .base import Message


class WhatsAppMessage(Message):

    def __init__(
        self,
        *,
        body: str = "",
        media: str | None = None,
        caption: str | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self._body = body
        self._media = media
        self._caption = caption

    def with_body(self, value: str):
        self._body = value
        return self

    def with_media(self, value: str):
        self._media = value
        return self

    def with_caption(self, value: str):
        self._caption = value
        return self

    @property
    def body(self):
        return self._body

    @property
    def media(self):
        return self._media

    @property
    def caption(self):
        return self._caption

    def to_payload(self):
        return {
            **super().to_payload(),
            "body": self.body,
            "media": self.media,
            "caption": self.caption,
        }

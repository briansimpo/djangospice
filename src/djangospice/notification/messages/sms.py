
from .base import Message


class SmsMessage(Message):

    def __init__(
        self,
        *,
        body: str = "",
        sender: str | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self._body = body
        self._sender = sender

    def with_body(self, value: str):
        self._body = value
        return self

    def with_sender(self, value: str):
        self._sender = value
        return self

    @property
    def body(self):
        return self._body

    @property
    def sender(self):
        return self._sender

    def to_payload(self):
        return {
            **super().to_payload(),
            "body": self.body,
            "sender": self.sender,
        }

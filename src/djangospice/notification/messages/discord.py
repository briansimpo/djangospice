
from typing import Any

from .base import Message


class DiscordMessage(Message):

    def __init__(
        self,
        *,
        content: str = "",
        embeds: list[dict[str, Any]] | None = None,
        username: str | None = None,
        avatar_url: str | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self._content = content
        self._embeds = list(embeds or [])
        self._username = username
        self._avatar_url = avatar_url

    def with_content(self, value: str):
        self._content = value
        return self

    def with_embed(self, value: dict):
        self._embeds.append(value)
        return self

    def with_embeds(self, *values: dict):
        self._embeds.extend(values)
        return self

    def with_username(self, value: str):
        self._username = value
        return self

    def with_avatar_url(self, value: str):
        self._avatar_url = value
        return self

    @property
    def content(self):
        return self._content

    @property
    def embeds(self):
        return self._embeds.copy()

    @property
    def username(self):
        return self._username

    @property
    def avatar_url(self):
        return self._avatar_url

    def to_payload(self):
        return {
            **super().to_payload(),
            "content": self.content,
            "embeds": self.embeds,
            "username": self.username,
            "avatar_url": self.avatar_url,
        }

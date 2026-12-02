
from typing import Any

from .base import Message


class SlackMessage(Message):

    def __init__(
        self,
        *,
        text: str = "",
        blocks: list[dict[str, Any]] | None = None,
        attachments: list[dict[str, Any]] | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self._text = text
        self._blocks = list(blocks or [])
        self._attachments = list(attachments or [])

    def with_text(self, value: str):
        self._text = value
        return self

    def with_block(self, value: dict):
        self._blocks.append(value)
        return self

    def with_blocks(self, *values: dict):
        self._blocks.extend(values)
        return self

    def set_blocks(self, *values: dict):
        self._blocks = list(values)
        return self

    def with_attachment(self, value: dict):
        self._attachments.append(value)
        return self

    def with_attachments(self, *values: dict):
        self._attachments.extend(values)
        return self

    @property
    def text(self):
        return self._text

    @property
    def blocks(self):
        return self._blocks.copy()

    @property
    def attachments(self):
        return self._attachments.copy()

    def to_payload(self):
        return {
            **super().to_payload(),
            "text": self.text,
            "blocks": self.blocks,
            "attachments": self.attachments,
        }

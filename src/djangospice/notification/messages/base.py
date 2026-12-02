
from typing import Any

from django.template.loader import render_to_string

from djangospice.core.serializable import Serializable


class Message(Serializable):
    """
    Base class for all notification messages.
    Supports constructor initialization and fluent configuration.
    """

    def __init__(
        self,
        *,
        template: str | None = None,
        context: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ):
        self._template = template
        self._context = dict(context or {})
        self._metadata = dict(metadata or {})

    # Fluent API

    def with_template(self, template: str, **context):
        self._template = template
        self._context.update(context)
        return self

    def with_context(self, context=None, **kwargs):
        self._context.update(context or {})
        self._context.update(kwargs)
        return self

    def with_metadata(self, metadata=None, **kwargs):
        self._metadata.update(metadata or {})
        self._metadata.update(kwargs)
        return self

    def render(self):
        if self._template:
            self._metadata["content"] = render_to_string(self._template,self._context)
        return self

    # Properties

    @property
    def template(self):
        return self._template

    @property
    def context(self):
        return self._context.copy()

    @property
    def metadata(self):
        return self._metadata.copy()

    # Serialization

    def to_payload(self) -> dict[str, Any]:
        return {
            "template": self._template,
            "context": self._context,
            "metadata": self._metadata,
        }

    def to_dict(self):
        return self.to_payload()


class HasActions:
    """Reusable action management."""

    def _init_actions(self, actions=None):
        self._actions = list(actions or [])

    def with_action(self, action):
        self._actions.append(action)
        return self

    def with_actions(self, *actions):
        self._actions.extend(actions)
        return self

    @property
    def actions(self):
        return self._actions.copy()

    def get_actions(self):
        return self.actions


class HasAttachments:
    """Reusable attachment management."""

    def _init_attachments(self, attachments=None):
        self._attachments = list(attachments or [])

    def with_attachment(self, attachment):
        self._attachments.append(attachment)
        return self

    def with_attachments(self, *attachments):
        self._attachments.extend(attachments)
        return self

    @property
    def attachments(self):
        return self._attachments.copy()

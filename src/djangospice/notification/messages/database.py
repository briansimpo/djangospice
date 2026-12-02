
from djangospice.exec.action import Action

from .base import Message, HasActions


class DatabaseMessage(Message, HasActions):

    def __init__(
        self,
        *,
        title: str = "",
        body: str = "",
        icon: str | None = None,
        image: str | None = None,
        url: str = "",
        actions: list[Action] | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self._title = title
        self._body = body
        self._icon = icon
        self._image = image
        self._url = url

        self._init_actions(actions)

    # Fluent API

    def with_title(self, value: str):
        self._title = value
        return self

    def with_body(self, value: str):
        self._body = value
        return self

    def with_icon(self, value: str):
        self._icon = value
        return self

    def with_image(self, value: str):
        self._image = value
        return self

    def with_url(self, value: str):
        self._url = value
        return self

    def with_action(self, action: Action):
        return HasActions.with_action(self, action)

    # Properties

    @property
    def title(self):
        return self._title

    @property
    def body(self):
        return self._body

    @property
    def icon(self):
        return self._icon

    @property
    def image(self):
        return self._image

    @property
    def url(self):
        return self._url

    # Serialization

    def to_payload(self):
        return {
            **super().to_payload(),
            "title": self._title,
            "body": self._body,
            "icon": self._icon,
            "image": self._image,
            "url": self._url,
            "actions": self.actions,
        }

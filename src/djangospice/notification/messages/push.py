
from .base import Message


class PushMessage(Message):

    def __init__(
        self,
        *,
        title: str = "",
        body: str = "",
        image: str | None = None,
        icon: str | None = None,
        sound: str | None = None,
        badge: int | None = None,
        click_action: str | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self._title = title
        self._body = body
        self._image = image
        self._icon = icon
        self._sound = sound
        self._badge = badge
        self._click_action = click_action

    # Fluent API

    def with_title(self, value: str):
        self._title = value
        return self

    def with_body(self, value: str):
        self._body = value
        return self

    def with_image(self, value: str):
        self._image = value
        return self

    def with_icon(self, value: str):
        self._icon = value
        return self

    def with_sound(self, value: str):
        self._sound = value
        return self

    def with_badge(self, value: int):
        self._badge = value
        return self

    def with_click_action(self, value: str):
        self._click_action = value
        return self

    # Properties

    @property
    def title(self):
        return self._title

    @property
    def body(self):
        return self._body

    @property
    def image(self):
        return self._image

    @property
    def icon(self):
        return self._icon

    @property
    def sound(self):
        return self._sound

    @property
    def badge(self):
        return self._badge

    @property
    def click_action(self):
        return self._click_action

    def to_payload(self):
        return {
            **super().to_payload(),
            "title": self.title,
            "body": self.body,
            "image": self.image,
            "icon": self.icon,
            "sound": self.sound,
            "badge": self.badge,
            "click_action": self.click_action,
        }

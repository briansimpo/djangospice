
from typing import Any

from djangospice.core.payload import Payload

from .base import Message, HasActions, HasAttachments


class MailMessage(Message, HasActions, HasAttachments):

    def __init__(
        self,
        *,
        subject: str = "",
        text: str = "",
        html: str | None = None,
        greeting: str | None = None,
        salutation: str | None = None,
        lines: list[str] | None = None,
        actions: list[dict] | None = None,
        from_email: str | None = None,
        reply_to: list[str] | None = None,
        cc: list[str] | None = None,
        bcc: list[str] | None = None,
        attachments: list[Any] | None = None,
        headers: dict | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self._subject = subject
        self._text = text
        self._html = html

        self._greeting = greeting
        self._salutation = salutation
        self._lines = list(lines or [])

        self._init_actions(actions)

        self._from_email = from_email
        self._reply_to = list(reply_to or [])
        self._cc = list(cc or [])
        self._bcc = list(bcc or [])

        self._init_attachments(attachments)
        self._headers = Payload(headers or {})

    # Fluent API

    def with_subject(self, value: str):
        self._subject = value
        return self

    def with_text(self, value: str):
        self._text = value
        return self

    def with_html(self, value: str):
        self._html = value
        return self

    def with_greeting(self, value: str):
        self._greeting = value
        return self

    def with_salutation(self, value: str):
        self._salutation = value
        return self

    def with_line(self, value: str):
        self._lines.append(value)
        return self

    def with_lines(self, *values: str):
        self._lines.extend(values)
        return self

    def set_lines(self, *values: str):
        self._lines = list(values)
        return self

    def with_action(self, text: str, url: str):
        self._actions.append({
            "text": text,
            "url": url,
        })
        return self

    def with_from_email(self, value: str):
        self._from_email = value
        return self

    def with_reply_to(self, *emails: str):
        self._reply_to.extend(emails)
        return self

    def with_cc(self, *emails: str):
        self._cc.extend(emails)
        return self

    def with_bcc(self, *emails: str):
        self._bcc.extend(emails)
        return self

    def with_header(self, key: str, value: str):
        self._headers[key] = value
        return self

    # Properties

    @property
    def subject(self):
        return self._subject

    @property
    def text(self):
        return self._text

    @property
    def html(self):
        return self._html

    @property
    def greeting(self):
        return self._greeting

    @property
    def salutation(self):
        return self._salutation

    @property
    def lines(self):
        return self._lines.copy()

    @property
    def from_email(self):
        return self._from_email

    @property
    def reply_to(self):
        return self._reply_to.copy()

    @property
    def cc(self):
        return self._cc.copy()

    @property
    def bcc(self):
        return self._bcc.copy()

    @property
    def headers(self):
        return self._headers

    # Build

    def build(self):
        if self._template:
            self.render()
            return self

        if not self._text:
            lines = []

            if self._greeting:
                lines.append(self._greeting)

            lines.extend(self._lines)

            for action in self._actions:
                lines.append(
                    f"{action['text']}: {action['url']}"
                )

            if self._salutation:
                lines.append(self._salutation)

            self._text = "\n\n".join(lines)

        return self

    # Serialization

    def to_payload(self):
        return {
            **super().to_payload(),
            "subject": self.subject,
            "text": self.text,
            "html": self.html,
            "greeting": self.greeting,
            "salutation": self.salutation,
            "lines": self.lines,
            "actions": self.actions,
            "from_email": self.from_email,
            "reply_to": self.reply_to,
            "cc": self.cc,
            "bcc": self.bcc,
            "attachments": self.attachments,
            "headers": self.headers,
        }

from typing import Any
from functools import partial
from django.db import transaction

from .tasks import dispatch

class CeleryAdapter:

    def dispatch(self, delivery_id: Any) -> None:
        
        transaction.on_commit(
            partial(dispatch.delay, delivery_id)
        )
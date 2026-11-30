from typing import Any
from .context import  active_reporter


class Reportable:

    def progress(self, current: int, total: int, message: str = "", **extra: Any) -> None:   
        reporter = active_reporter.get()
        if reporter:
            reporter.progress(
                job=self,
                current=current,
                total=total,
                message=message,
                **extra,
            )
        


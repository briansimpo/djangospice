from abc import ABC, abstractmethod
from typing import  Any


class EventListener(ABC):
    """
    Base class for handling a specific event.
    """
    should_queue: bool = True
    

    @abstractmethod
    def handle(self, event: Any, *args, **kwargs) -> None:
        """Handle an event."""
        raise NotImplementedError
   



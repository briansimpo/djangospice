from djangospice.events import EventListener, listen
from djangospice.queue import ShouldQueue
$event_import


$listener_decorator
class ${class_name}(EventListener, ShouldQueue):

    def handle(self, event:${event_class}, *args, **kwargs):
        pass

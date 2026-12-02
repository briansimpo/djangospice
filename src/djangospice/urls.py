from django.urls import include, path

from djangospice.package.routing import Routing
from djangospice.socket.consumers import DefaultConsumer



def http_urlpatterns():
    return include(Routing.build_urlpatterns())


def websocket_urlpatterns():
    return [
        path(
            "ws/realtime/",
            DefaultConsumer.as_asgi(),
            name="djangospice-realtime",
        ),
        *Routing.collect_urlpatterns(
            module_type="websocket",
            attribute="websocket_urlpatterns",
        ),
    ]


from .utils import get_admin_app_title, get_app_name
from .urls import websocket_urlpatterns, http_urlpatterns
from .discovery import packages


__all__ = [
    "get_admin_app_title",
    "get_app_name",
    "websocket_urlpatterns",
    "http_urlpatterns",
    "packages"
]
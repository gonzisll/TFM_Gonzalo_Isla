from django.urls import re_path
from . import channel_layer_consumers

websocket_urlpatterns = [
    re_path(r'ws/alertas/$', channel_layer_consumers.SuricataConsumer.as_asgi()),
]


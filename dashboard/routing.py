from django.urls import re_path
from . import channel_layer_consumers as consumers

websocket_urlpatterns = [
    re_path(r"ws/alertas/$", consumers.SuricataConsumer.as_asgi()),
]

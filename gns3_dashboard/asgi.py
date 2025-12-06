"""
ASGI config for gns3_dashboard project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "gns3_dashboard.settings")

# Django setup debe hacerse ANTES de importar routing y otros módulos
django_asgi_app = get_asgi_application()

# Ahora importar Channels y otros módulos
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from dashboard.routing import websocket_urlpatterns

# Iniciar el watcher de MongoDB
from dashboard.mongodb_watcher import watch_alerts
print("[ASGI] Iniciando MongoDB watcher...")
watch_alerts()

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            websocket_urlpatterns
        )
    ),
})
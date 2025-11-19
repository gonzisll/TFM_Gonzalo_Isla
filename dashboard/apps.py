from django.apps import AppConfig
import threading
import os

class DashboardConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "dashboard"

    def ready(self):
        """Inicia el watcher solo en el proceso principal (no en el reloader)."""
        # Evita ejecutar dos veces con el StatReloader
        if os.environ.get("RUN_MAIN") != "true":
            return

        from .mongodb_watcher import watch_alerts

        watcher_thread = threading.Thread(target=watch_alerts, daemon=True)
        watcher_thread.start()
        print("🚀 Watcher de MongoDB iniciado dentro del proceso Django")

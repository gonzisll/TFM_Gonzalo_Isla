import json
from channels.generic.websocket import AsyncWebsocketConsumer
from datetime import datetime

class SuricataConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add("alertas_suricata", self.channel_name)
        await self.accept()
        print("Cliente conectado correctamente al grupo alertas_suricata")

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("alertas_suricata", self.channel_name)

    async def send_alerta(self, event):
        data = event["data"]

        # 🔧 Convertir datetime a string (formato legible)
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.strftime("%Y-%m-%d %H:%M:%S")

        print("Enviando alerta al cliente:", data)

        # Enviar al navegador
        await self.send(text_data=json.dumps(data))

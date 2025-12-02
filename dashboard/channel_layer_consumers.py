import json
from channels.generic.websocket import AsyncWebsocketConsumer
from datetime import datetime

class SuricataConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add("alertas_suricata_externo", self.channel_name)
        await self.accept()
        await self.channel_layer.group_add("alertas_suricata_interno", self.channel_name)
        await self.accept()
        print("Cliente conectado correctamente al grupo alertas_suricata")

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("alertas_suricata_externo", self.channel_name)
        await self.channel_layer.group_discard("alertas_suricata_interno", self.channel_name)


    async def send_alerta(self, event):
        data = event.get("data", {}) if isinstance(event, dict) else {}

        # Determinar colección/origen (se aceptan claves comunes)
        collection = (event.get("collection"))
        
        if collection and "extern" in str(collection).lower():
            data = {"router": "CPD-Externo1", **data}
        elif collection and "intern" in str(collection).lower():
            data = {"router": "CPD-Interno1", **data}

        # 🔧 Convertir datetime a string (formato legible)
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.strftime("%Y-%m-%d %H:%M:%S")

        print("Enviando alerta al cliente:", data)

        # Enviar al navegador
        await self.send(text_data=json.dumps(data))

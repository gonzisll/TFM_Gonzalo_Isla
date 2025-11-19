from pymongo import MongoClient
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
import json
import datetime

def watch_alerts():
    # Conectar a la réplica primaria
    client = MongoClient(
        "mongodb://localhost:27017",
        replicaSet="rs0" 
    )
    db = client["ipv6_alerts"]
    collection = db["dashboard_alertasuricata"]

    channel_layer = get_channel_layer()

    print("👀 Escuchando cambios en MongoDB...")

    try:
        # Change Stream con full_document para obtener el documento completo en inserts/updates
        with collection.watch(full_document="updateLookup") as stream:
            for change in stream:
                if change["operationType"] == "insert":
                    doc = change["fullDocument"]

                    # Preparar datos para enviar
                    data = {
                        "time": doc.get("time", datetime.datetime.utcnow()),
                        "alert_type": doc.get("alert_type", ""),
                        "category": doc.get("category", ""),
                        "severity": doc.get("severity", 0),
                        "protocol": doc.get("protocol", ""),
                        "source": doc.get("source", ""),
                        "src_port": doc.get("src_port", ""),
                        "destination": doc.get("destination", ""),
                        "dest_port": doc.get("dest_port", ""),
                        "extra_info": doc.get("extra_info", "")
                    }

                    # Confirmación de recepción
                    print("Recibido insert:", json.dumps(data, default=str))

                    # Enviar al grupo de alertas
                    async_to_sync(channel_layer.group_send)(
                        "alertas_suricata",
                        {"type": "send_alerta", "data": data}
                    )

                    # Confirmación de envío
                    print("Alerta enviada al channel layer")

    except Exception as e:
        print("Error en watcher:", e)


from pymongo import MongoClient
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
import json
import datetime
import threading

def _watch_collection(collection, channel_layer, origin_name):
    print(f"Escuchando cambios en colección: {collection.name} ({origin_name})")
    try:
        with collection.watch(full_document="updateLookup") as stream:
            for change in stream:
                if change.get("operationType") == "insert":
                    doc = change.get("fullDocument", {})

                    data = {
                        "router": doc.get(origin_name),
                        "time": doc.get("time", datetime.datetime.now(datetime.timezone.utc)),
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

                    #print(f"Recibido insert ({origin_name}):", json.dumps(data, default=str))

                    try:
                        async_to_sync(channel_layer.group_send)(
                            "alertas_suricata",
                            {"type": "send_alerta", "data": data}
                        )
                    except RuntimeError as e:
                        # Ocurre al apagar el intérprete: dejar de procesar y salir del hilo
                        print(f"Watcher {origin_name} deteniéndose por RuntimeError:", e)
                        return
                    except Exception as e:
                        print(f"Error enviando alerta al channel layer ({origin_name}):", e)
                        # opcional: continue para seguir procesando futuros cambios

                    #print(f"Alerta enviada al channel layer ({origin_name})")
    except Exception as e:
        print(f"Error en watcher ({origin_name}):", e)
# ...existing code...
def watch_alerts():
    # Conectar a la réplica primaria
    client = MongoClient(
        "mongodb://localhost:27017",
        replicaSet="rs0"
    )
    db = client["ipv6_alerts"]
    collection_interno = db["alertas_suricata_interno"]
    collection_externo = db["alertas_suricata_externo"]

    channel_layer = get_channel_layer()

    print("Iniciando watchers para interno y externo...")

    threads = []
    t_interno = threading.Thread(
        target=_watch_collection,
        args=(collection_interno, channel_layer, "CPD-Interno1"),
        name="watch_interno",
        daemon=True
    )
    t_externo = threading.Thread(
        target=_watch_collection,
        args=(collection_externo, channel_layer, "CPD-Externo1"),
        name="watch_externo",
        daemon=True
    )

    threads.extend([t_interno, t_externo])

    for t in threads:
        t.start()


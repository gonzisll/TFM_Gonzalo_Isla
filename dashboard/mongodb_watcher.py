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
                    
                    # Obtener timestamp y formatearlo
                    time_val = doc.get("time", datetime.datetime.now(datetime.timezone.utc))
                    if isinstance(time_val, datetime.datetime):
                        formatted_time = time_val.strftime("%H:%M:%S : %d/%m/%Y")
                    else:
                        formatted_time = str(time_val)

                    data = {
                        "router": origin_name,
                        "time": formatted_time,
                        "alert_type": doc.get("alert_type", ""),
                        "category": doc.get("category", ""),
                        "severity": doc.get("severity", 0),
                        "source": doc.get("source", ""),
                        "src_port": doc.get("src_port", ""),
                        "destination": doc.get("destination", ""),
                        "dest_port": doc.get("dest_port", ""),
                        "extra_info": doc.get("extra_info", "")
                    }

                    #print(f"Recibido insert ({origin_name}):", json.dumps(data, default=str))

                    try:
                        async_to_sync(channel_layer.group_send)(
                            "alertas",
                            {"type": "alerta_message", "data": data}
                        )
                    except RuntimeError as e:
                        # Ocurre al apagar el intérprete: dejar de procesar y salir del hilo
                        print(f"Watcher {origin_name} deteniéndose por RuntimeError:", e)
                        return
                    except Exception as e:
                        print(f"Error enviando alerta al channel layer ({origin_name}):", e)
                        # opcional: continue para seguir procesando futuros cambios

    except Exception as e:
        print(f"Error en watcher ({origin_name}):", e)

def watch_alerts():
    # Conectar a la réplica primaria
    client = MongoClient(
        "mongodb://localhost:27017",
        replicaSet="rs0"
    )
    db = client["ipv6_alerts"]
    collection_cpd_interno = db["alertas_suricata_cpd_interno"]
    collection_cpd_externo = db["alertas_suricata_cpd_externo"]
    collection_rectorado = db["alertas_suricata_rectorado"]

    channel_layer = get_channel_layer()

    print("Iniciando watchers para cpd y rectorado...")

    threads = []
    t_cpd_interno = threading.Thread(
        target=_watch_collection,
        args=(collection_cpd_interno, channel_layer, "CPD Interno"),
        name="watch_cpd_interno",
        daemon=True
    )
    t_cpd_externo = threading.Thread(
        target=_watch_collection,
        args=(collection_cpd_externo, channel_layer, "CPD Externo"),
        name="watch_cpd_externo",
        daemon=True
    )
    t_rectorado = threading.Thread(
        target=_watch_collection,
        args=(collection_rectorado, channel_layer, "Rectorado"),
        name="watch_rectorado",
        daemon=True
    )


    threads.extend([t_cpd_interno, t_cpd_externo, t_rectorado])
    for t in threads:
        t.start()   


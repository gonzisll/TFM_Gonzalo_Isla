import socket
import threading
import re
import json
from datetime import datetime
import pymongo

HOST = '192.168.122.1'
PORT = 5000

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "ipv6_alerts"

COLLECTION_RECTORADO = "alertas_suricata_rectorado"
COLLECTION_CPD_INTERNO = "alertas_suricata_cpd_interno"
COLLECTION_CPD_EXTERNO = "alertas_suricata_cpd_externo"

# Regex y helpers adaptados del convert_fast_to_json.py
pattern = re.compile(
    r'^(?P<timestamp>\S+)\s+\[\*\*\]\s+\[(?P<gid>\d+):(?P<sid>\d+):(?P<rev>\d+)\]\s+'
    r'(?P<msg>.*?)\s+\[\*\*\]\s+\[Classification: (?P<classification>[^\]]*)\]\s+'
    r'\[Priority: (?P<priority>\d+)\]\s+\{(?P<ipclass>[^\}]+)\}\s+'
    r'(?P<src_raw>[^ ]+)\s+->\s+(?P<dst_raw>[^ ]+)'
    r'( (?P<extra>.*))?$'
)

def split_addr(token):
    m = re.match(r'^\[([^\]]+)\](?::(\d+))?$', token)
    if m:
        return m.group(1), m.group(2) or ""
    if token.count(':') >= 2:
        return token, ""
    parts = token.rsplit(':', 1)
    if len(parts) == 2 and parts[1].isdigit():
        return parts[0], parts[1]
    return token, ""

def parse_alert_line(line):
    """Parsea una línea de log y devuelve un dict listo para insertar en MongoDB."""
    line = line.strip()
    if not line:
        return None
    m = pattern.match(line)
    if not m:
        return None
    try:
        dt = datetime.strptime(m.group("timestamp"), "%d/%m/%Y-%H:%M:%S.%f")
        timestamp = dt  # Guardar el objeto datetime original
    except Exception:
        timestamp = m.group("timestamp")
    msg = m.group("msg") or ""
    # Preferir ipclass (p. ej. {IPv6-Frag}) frente al primer token del msg (p. ej. "SURICATA")
    tipo_alerta = (m.group("ipclass") or "").strip()
    if not tipo_alerta:
        tipo_alerta = msg.split()[0] if msg else ""
    src, src_port = split_addr(m.group("src_raw"))
    dst, dst_port = split_addr(m.group("dst_raw"))
    #src 'fe80:0000:0000:0000:0cab:c574:52a0:37dd:136' : cuenta los grupos, sobra el último número
    if src.count(':') > 7:
        src_parts = src.split(':')
        src = ':'.join(src_parts[:-1])
        src_port = src_parts[-1]
    if dst.count(':') > 7:
        dst_parts = dst.split(':')
        dst = ':'.join(dst_parts[:-1])
        dst_port = dst_parts[-1]


    alert = {
        "time": timestamp,
        "alert_type": tipo_alerta,
        "category": m.group("classification") if m.group("classification") != "(null)" else "",
        "severity": int(m.group("priority")),
        "source": src,
        "src_port": src_port,
        "destination": dst,
        "dest_port": dst_port,
        "extra_info": msg,
    }
    return alert

# Crear cliente mongo una vez (thread-safe)
mongo_client = pymongo.MongoClient(MONGO_URI)
db = mongo_client[DB_NAME]

def process_alert_line(line, collection_name):
    """Convierte la línea en dict e inserta en la colección MongoDB indicada."""
    try:
        #print(line.strip())
        alert = parse_alert_line(line)
        if not alert:
            print("[WARN] Línea no parseable, se ignora:", line.strip())
            return
        col = db[collection_name]
        col.insert_one(alert)
        #print("Alerta insertada en MongoDB:", collection_name)
    except Exception as e:
        print("Error al procesar la alerta:", e)

def handle_client(conn, addr):
    """Maneja una conexión de cliente en un hilo separado."""
    print(f"[+] Conectado con {addr}")
    try:
        with conn, conn.makefile('r') as f:
            for line in f:
                if line.strip():
                    if addr[0] == '192.168.122.182':  # IP del IDS interno
                        process_alert_line(line, COLLECTION_CPD_INTERNO)
                    elif addr[0] == '192.168.122.44':  # IP del IDS externo
                        process_alert_line(line, COLLECTION_CPD_EXTERNO)
                    else:
                        process_alert_line(line, COLLECTION_RECTORADO)
    except Exception as e:
        print(f"[ERROR] Conexión {addr} fallida: {e}")
    finally:
        print(f"[-] Desconectado {addr}")

def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen()
        print(f"[+] Servidor escuchando en {HOST}:{PORT}")

        while True:
            conn, addr = s.accept()
            client_thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            client_thread.start()

if __name__ == "__main__":
    main()
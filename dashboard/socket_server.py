import socket
import subprocess
import threading

HOST = '192.168.122.1'
PORT = 5000

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "ipv6_alerts"
COLLECTION_EXTERNO = "alertas_suricata_externo"
COLLECTION_INTERNO = "alertas_suricata_interno"

CONVERT_SCRIPT = '/home/gonzalo/tfm/bbdd_gns3/convert_fast_to_json.py'
LOG_PATH = '/home/gonzalo/tfm/bbdd_gns3/fast.log'
JSON_PATH = '/home/gonzalo/tfm/bbdd_gns3/bbdd.json'

def process_alert_line(line, collection):
    """Ejecuta los comandos de conversión e importación."""
    print(f"[ALERTA] {line.strip()}")
    try:
        subprocess.run(
            ['/usr/bin/python3', CONVERT_SCRIPT],
            check=True,
            capture_output=True
        )
                
        subprocess.run(
            [
                'mongoimport',
                '--db', DB_NAME,
                '--collection', collection,
                '--file', JSON_PATH,
                '--jsonArray'
            ],
            check=True,
            capture_output=True
        )

        print("Alerta convertida e importada en MongoDB.")
    except subprocess.CalledProcessError as e:
        print("Error al procesar la alerta:")
        print(e.stderr.decode(errors='ignore'))

def handle_client(conn, addr):
    """Maneja una conexión de cliente en un hilo separado."""
    print(f"[+] Conectado con {addr}")
    try:
        with conn, conn.makefile('r') as f:
            for line in f:
                if line.strip():
                    with open(LOG_PATH, 'a') as log_file:
                        log_file.write(line)
                    if (addr[0] == '192.168.122.182'):  # IP del IPS interno
                        process_alert_line(line, COLLECTION_INTERNO)
                    else:
                        process_alert_line(line, COLLECTION_EXTERNO)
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
            # Crear un hilo para cada cliente
            client_thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            client_thread.start()

if __name__ == "__main__":
    main()

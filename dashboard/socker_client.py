import socket
import time
import os

HOST = '192.168.122.1'
PORT = 5000
LOG_PATH = '/var/log/suricata/fast.log'


def follow(file):
    """Lee nuevas líneas al final del archivo en tiempo real."""
    file.seek(0, os.SEEK_END)
    while True:
        line = file.readline()
        if not line:
            time.sleep(0.5)
            continue
        yield line


def send_updates():
    while True:
        try:
            print(f" [+] Conectando a {HOST}:{PORT}...")
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect((HOST, PORT))
                print("[+] Conectado. Monitoreando fast.log...")
                with open(LOG_PATH, 'r') as f:
                    for line in follow(f):
                        s.sendall(line.encode())
        except (ConnectionRefusedError, OSError):
            print("[!] No se puede conectar al servidor. Reintentando en 3s...")
            time.sleep(5)


if __name__ == "__main__":
    send_updates()
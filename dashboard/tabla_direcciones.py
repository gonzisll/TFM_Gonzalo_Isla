import subprocess
import json
import re

def obtener_contenedores():
    """Obtiene los IDs de los contenedores en ejecución."""
    resultado = subprocess.run(["docker", "ps", "--format", "{{.ID}}"], capture_output=True, text=True)
    return resultado.stdout.strip().splitlines()

def ejecutar_comando(contenedor, comando):
    """Ejecuta un comando dentro de un contenedor Docker."""
    resultado = subprocess.run(["docker", "exec", contenedor] + comando, capture_output=True, text=True)
    return resultado.stdout.strip()

def obtener_hostname(contenedor):
    return ejecutar_comando(contenedor, ["hostname"])

def obtener_interfaces(contenedor):
    salida = ejecutar_comando(contenedor, ["ip", "a"])
    interfaces = {}
    interfaz_actual = None

    for linea in salida.splitlines():
        # Detecta nombre de interfaz
        match_iface = re.match(r"^\d+: ([^:]+):", linea)
        if match_iface:
            interfaz_actual = match_iface.group(1)
            continue

        if not interfaz_actual or interfaz_actual == "lo":
            continue

        # IPv4 válida
        match_ipv4 = re.search(r"inet (\d+\.\d+\.\d+\.\d+)/\d+", linea)
        if match_ipv4:
            ipv4 = match_ipv4.group(1)
            if not ipv4.startswith("127."):
                interfaces[interfaz_actual] = ipv4

        # IPv6 válida
        match_ipv6 = re.search(r"inet6 ([0-9a-fA-F:]+(/[0-9]+)?)", linea)
        if match_ipv6:
            ipv6 = match_ipv6.group(1)
            if not ipv6.startswith("fe80") and ipv6 != "::1/128":
                interfaces[interfaz_actual] = ipv6

    return interfaces


def obtener_qemus():
    """Obtiene una lista de QEMU detectados mediante la tabla ARP."""
    resultado = subprocess.run(["arp", "-an"], capture_output=True, text=True)
    qemus = []

    for linea in resultado.stdout.splitlines():
        # Ignorar entradas incompletas
        if "<incomplete>" in linea:
            continue
            
        match = re.match(r".*\((\d+\.\d+\.\d+\.\d+)\).*on\s+(\S+)", linea)
        if match:
            ip, interfaz = match.groups()
            # Ignorar wlp1s0 (WiFi host)
            if interfaz != "wlp1s0" :
                qemus.append((ip, interfaz))

    return qemus


def obtener_hostname_qemu(ip):
    """Obtiene el hostname de la VM mediante SSH."""
    # Intentar con credenciales de OSBoxes
    try:
        resultado = subprocess.run(
            ["sshpass", "-p", "osboxes.org", "ssh", "-o", "StrictHostKeyChecking=no", 
             "-o", "ConnectTimeout=3", "osboxes@" + ip, "hostname"],
            capture_output=True, text=True, timeout=5
        )
        if resultado.returncode == 0:
            return resultado.stdout.strip()
    except Exception:
        pass
    
    # Intentar con credenciales de Kali
    try:
        resultado = subprocess.run(
            ["sshpass", "-p", "toor", "ssh", "-o", "StrictHostKeyChecking=no", 
             "-o", "ConnectTimeout=3", "kali@" + ip, "hostname"],
            capture_output=True, text=True, timeout=5
        )
        if resultado.returncode == 0:
            return resultado.stdout.strip()
    except Exception:
        pass
    
    return f"qemu-{ip.replace('.', '-')}"  # fallback genérico


def obtener_interfaces_qemu(ip, interfaz_host):
    """Obtiene las interfaces de la VM mediante SSH."""
    # Intentar primero con OSBoxes
    try:
        resultado = subprocess.run(
            ["sshpass", "-p", "osboxes.org", "ssh", "-o", "StrictHostKeyChecking=no",
             "-o", "ConnectTimeout=3", "osboxes@" + ip, "ip a"],
            capture_output=True, text=True, timeout=5
        )
        
        if resultado.returncode == 0:
            interfaces = {}
            interfaz_actual = None
            
            for linea in resultado.stdout.splitlines():
                # Detecta nombre de interfaz
                match_iface = re.match(r"^\d+: ([^:]+):", linea)
                if match_iface:
                    interfaz_actual = match_iface.group(1)
                    continue

                if not interfaz_actual or interfaz_actual == "lo":
                    continue

                # IPv4 válida
                match_ipv4 = re.search(r"inet (\d+\.\d+\.\d+\.\d+)/\d+", linea)
                if match_ipv4:
                    ipv4 = match_ipv4.group(1)
                    if not ipv4.startswith("127."):
                        interfaces[interfaz_actual] = ipv4

                # IPv6 válida
                match_ipv6 = re.search(r"inet6 ([0-9a-fA-F:]+(/[0-9]+)?)", linea)
                if match_ipv6:
                    ipv6 = match_ipv6.group(1)
                    if not ipv6.startswith("fe80") and ipv6 != "::1/128":
                        interfaces[interfaz_actual] = ipv6
            
            if interfaces:
                return interfaces
    except Exception:
        pass
    
    # Intentar con Kali
    try:
        resultado = subprocess.run(
            ["sshpass", "-p", "toor", "ssh", "-o", "StrictHostKeyChecking=no",
             "-o", "ConnectTimeout=3", "kali@" + ip, "ip a"],
            capture_output=True, text=True, timeout=5
        )
        
        if resultado.returncode == 0:
            interfaces = {}
            interfaz_actual = None
            
            for linea in resultado.stdout.splitlines():
                # Detecta nombre de interfaz
                match_iface = re.match(r"^\d+: ([^:]+):", linea)
                if match_iface:
                    interfaz_actual = match_iface.group(1)
                    continue

                if not interfaz_actual or interfaz_actual == "lo":
                    continue

                # IPv4 válida
                match_ipv4 = re.search(r"inet (\d+\.\d+\.\d+\.\d+)/\d+", linea)
                if match_ipv4:
                    ipv4 = match_ipv4.group(1)
                    if not ipv4.startswith("127."):
                        interfaces[interfaz_actual] = ipv4

                # IPv6 válida
                match_ipv6 = re.search(r"inet6 ([0-9a-fA-F:]+(/[0-9]+)?)", linea)
                if match_ipv6:
                    ipv6 = match_ipv6.group(1)
                    if not ipv6.startswith("fe80") and ipv6 != "::1/128":
                        interfaces[interfaz_actual] = ipv6
            
            if interfaces:
                return interfaces
    except Exception as e:
        print(f"  Error SSH a {ip}: {e}")
    
    return {interfaz_host: ip}  # fallback



def construir_json():
    data = {}
    contenedores = obtener_contenedores()

    # --- Docker ---
    for cont in contenedores:
        nombre = obtener_hostname(cont)
        puertos = obtener_interfaces(cont)
        if puertos:
            data[nombre] = {"puertos": puertos}
        else:
            print(f"  {nombre}: sin direcciones válidas (solo loopback/link-local)")

    # --- QEMU ---
    qemus = obtener_qemus()
    for ip, interfaz in qemus:
        nombre = obtener_hostname_qemu(ip)
        puertos = obtener_interfaces_qemu(ip, interfaz)
        data[nombre] = {"puertos": puertos}

    return data


if __name__ == "__main__":
    red = construir_json()
    
    ruta_json = "/home/gonzalo/tfm/gns3_dashboard/dashboard/static/json/direcciones.json"
    with open(ruta_json, "w") as f:
        json.dump(red, f, indent=4)

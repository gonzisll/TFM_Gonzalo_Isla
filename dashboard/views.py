from concurrent.futures import process
from datetime import timezone
import json
import os
import subprocess
import shlex
import psutil
import uuid
import shutil
import json, traceback, logging
import re



from django.shortcuts import render, redirect
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from dash import Input, Output, html
from pyparsing import line
from dashboard.grafo import generar_grafo_json
from dashboard.models import AlertaSuricata
from .tabla_direcciones import construir_json 
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from pymongo import MongoClient
from django.http import JsonResponse, HttpResponseNotAllowed
from .models import NftRule


def grafo(request):
    graph_data = generar_grafo_json()
    return render(request, "dashboard/grafo.html", {"graph_json": json.dumps(graph_data)})

def terminales(request):
    return render(request, "dashboard/terminales.html")

def direccionamiento(request):
    return render(request, "dashboard/direccionamiento.html")




def parse_nft_output(raw):
    tables = []
    current_table = None
    current_chain = None

    for line in raw.splitlines():
        line = line.strip()

        # Detecta tabla
        if line.startswith("table "):
            # ej: table inet filter { # handle 3
            parts = line.split()
            type = f"{parts[1]}"
            name = f"{parts[2]}"
            handle = line.split("# handle")[-1].strip() if "# handle" in line else None

            current_table = {
                "table_type": type,
                "name": name,
                "handle": handle,
                "chains": []
            }
            tables.append(current_table)
            continue

        # Detecta chain
        if line.startswith("chain "):
            # ej: chain input { # handle 1
            parts = line.split()
            name = parts[1]
            handle = line.split("# handle")[-1].strip() if "# handle" in line else None

            current_chain = {
                "name": name,
                "handle": handle,
                "type": None,
                "policy": None,
                "rules": []
            }

            if current_table:
                current_table["chains"].append(current_chain)
            continue

        # Detecta línea de tipo/policy
        if line.startswith("type "):
            # ejemplo completo:
            # type filter hook input priority filter; policy accept;
            if current_chain:
                parts = line.split(";")
                # Primera parte: type XXX ....
                first = parts[0].split()
                if len(first) > 1:
                    current_chain["type"] = first[1]
                # Política
                if "policy" in line:
                    policy = line.split("policy")[1].split(";")[0].strip()
                    current_chain["policy"] = policy
            continue

        # Detecta regla: cualquier línea con "# handle"
        if "# handle" in line and current_chain:
            handle = line.split("# handle")[-1].strip()
            rule_text = line.split("# handle")[0].rstrip()

            current_chain["rules"].append({
                "line": rule_text,
                "handle": handle
            })
            continue

    return {"tables": tables}


def show_nft_rules(request):
    playbook = os.path.join(settings.BASE_DIR, "dashboard/ansible/get_nftable.yml")
    inventory = os.path.join(settings.BASE_DIR, "dashboard/ansible/hosts.ini")

    # Ejecutar playbook
    process = subprocess.run(
        ["ansible-playbook", "-i", inventory, playbook],
        capture_output=True,
        text=True
    )

    # Extraer msg del debug
    raw_nft = ""
    for line in process.stdout.splitlines():
        line = line.strip()
        if line.startswith('"msg":'):
            raw_nft = line.split(":", 1)[1].strip().rstrip(",")
            if raw_nft.startswith('"') and raw_nft.endswith('"'):
                raw_nft = raw_nft[1:-1].encode("utf-8").decode("unicode_escape")
            break

    print("Salida nftables:", raw_nft)

    # Parsear a estructura compatible con tu HTML
    nft_output = parse_nft_output(raw_nft)

    return render(request, "dashboard/show_nft_rules.html", {
        "nft_output": nft_output
    })

def ips(request):
    # Trae todas las alertas, ordenadas por fecha descendente
    #alertas = AlertaSuricata.objects.all().order_by('-time')
    client = MongoClient(
        "mongodb://localhost:27017",
        replicaSet="rs0" 
    )
    db = client["ipv6_alerts"]
    collection = db["dashboard_alertasuricata"]

    # Obtener todas las alertas existentes
    alertas = list(collection.find({}, {"_id": 0}))  # Excluir el _id si no lo necesitas

    return render(request, "dashboard/ips.html", {"alertas": alertas})

def nftable(request, temp_id=None):
    data = TEMP_DATA.get(temp_id, {})
    return render(request, "dashboard/nftable_rule.html", {"data": data})

def tabla_direcciones(request):
    try:
        resultado = subprocess.run(
            ["python3", "dashboard/tabla_direcciones.py"],
            capture_output=True, text=True
        )

        # Elimina líneas de texto extra antes o después del JSON
        salida = resultado.stdout.strip()

        # Extrae solo el bloque JSON (por si hay texto antes tipo "Archivo actualizado...")
        inicio_json = salida.find('{')
        if inicio_json != -1:
            salida = salida[inicio_json:]

        # Convierte el texto en objeto Python
        data = json.loads(salida)

        # Devuelve el JSON tal cual
        return JsonResponse(data, safe=False)

    except Exception as e:
        return JsonResponse({"error": str(e)})

ttyd_processes = {}

@csrf_exempt  #  en producción usar CSRF correctamente
def launch_ttyd(request):
    if request.method == 'POST':
        # Leer JSON del request
        data = json.loads(request.body)
        telnet_port = data.get('port')  # esto es un string
        if telnet_port is None:
            return HttpResponse("No se envió el puerto", status=400)
        
        # Convertir a entero
        telnet_port = int(telnet_port)
        http_port = 10000 + telnet_port

        # Terminar proceso existente
        if http_port in ttyd_processes:
            proc = ttyd_processes[http_port]
            if proc.poll() is None:
                proc.terminate()
            del ttyd_processes[http_port]

        # Lanzar ttyd
        ttyd_cmd = f"ttyd --writable -p {http_port} telnet localhost {telnet_port}"
        proc = subprocess.Popen(shlex.split(ttyd_cmd))
        ttyd_processes[http_port] = proc

        # Devolver iframe como HTML
        iframe_html = f'<iframe src="http://localhost:{http_port}" style="width:100%; height:500px; border:1px solid #ccc;"></iframe>'
        return HttpResponse(iframe_html)

    return HttpResponse(status=405)


# Diccionario temporal para almacenar datos (solo para ejemplo; en producción, usar DB o cache)
TEMP_DATA = {}

@csrf_protect
def submit_alert(request):
    if request.method == "POST":
        temp_id = str(uuid.uuid4())
        TEMP_DATA[temp_id] = request.POST.dict()
        print(f"Datos guardados con ID: {temp_id}")
        return redirect(f"/nftable/{temp_id}/")
    

logger = logging.getLogger(__name__)
@csrf_exempt
def ejecutar_nftables(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    try:
        body = request.body.decode("utf-8")
        if not body:
            return JsonResponse({"error": "empty body"}, status=400)
        data = json.loads(body)
        rules = data.get("rules")
        if not rules:
            return JsonResponse({"error": '"rules" field missing or empty'}, status=400)
    except json.JSONDecodeError:
        return JsonResponse({"error": "invalid JSON"}, status=400)

    # Separar reglas por líneas
    raw_rules = data.get("rules")
    rules = [line.strip() for line in raw_rules.split("\n") if line.strip()]
    grupo = "cpd_externo"

    playbook = os.path.join(settings.BASE_DIR, "dashboard", "ansible", "execute_nftable.yml")
    inventory = os.path.join(settings.BASE_DIR, "dashboard", "ansible", "hosts.ini")

    resultados = []
    print(f"Reglas a aplicar: {rules}")
    # Pasar todas las reglas como lista al playbook
    try:
        process = subprocess.run(
            [
                "ansible-playbook",
                "-i", inventory,
                playbook,
                "--extra-vars", json.dumps({"nft_rules": rules})
            ],
            capture_output=True,
            text=True,
            timeout=300
        )
        print(process.stdout)
    except Exception as e:
        resultados.append({
            "reglas": rules,
            "error": str(e)
        })
    return JsonResponse({"resultados": resultados}, safe=False, status=200)




@csrf_exempt
def rule_timeout_deleted(request):
    if request.method != 'POST':
        return JsonResponse({"error": "POST required"}, status=400)

    try:
        data = json.loads(request.body.decode('utf-8'))
        ids = data.get("rules_to_delete", [])

        if not isinstance(ids, list):
            return JsonResponse({"error": "rules_to_delete must be a list"}, status=400)

        deleted = NftRule.objects.filter(id__in=ids).delete()

        return JsonResponse({
            "status": "ok",
            "deleted_count": deleted[0]
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)




@csrf_exempt  # Solo si no quieres CSRF, pero es mejor mantenerlo
def delete_table(request, name, table_type):
    if request.method == "POST":
        try:
            playbook = os.path.join(settings.BASE_DIR, "dashboard/ansible/delete_nft_table.yml")
            inventory = os.path.join(settings.BASE_DIR, "dashboard/ansible/hosts.ini")

            subprocess.run(
                ["ansible-playbook", "-i", inventory, playbook, "--extra-vars", f"table_name={name} table_type={table_type}"],
                check=True
            )
        except subprocess.CalledProcessError as e:
            return JsonResponse({'error': str(e)}, status=500)
        return JsonResponse({'success': True})
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)
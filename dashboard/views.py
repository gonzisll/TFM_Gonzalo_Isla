import json
import os
import subprocess
import shlex
import psutil
import uuid
import shutil
import json, traceback, logging



from django.shortcuts import render, redirect
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from dash import Input, Output, html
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

def show_nft_rules(request):
    return render(request, "dashboard/show_nft_rules.html")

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
    rules = data.get("rules")
    grupo = "CPD-Externo"

    if not rules:
        return JsonResponse({"error": "No se envió 'rules' en el JSON"}, status=400)

    if not grupo:
        return JsonResponse({"error": "No se envió 'group' en el JSON"}, status=400)

    # Separar reglas por líneas
    reglas = [r.strip() for r in rules.split("\n") if r.strip()]

    playbook = os.path.join(settings.BASE_DIR, "dashboard", "ansible", "nftable.yml")
    inventory = os.path.join(settings.BASE_DIR, "dashboard", "ansible", "hosts.ini")

    resultados = []

    # Pasar todas las reglas como lista al playbook
    try:
        process = subprocess.run([
            "ansible-playbook",
            "-i", inventory,
            playbook,
            "-e", f"target_group={grupo}",
            "-e", f"show_nft_rules={reglas}"
        ], capture_output=True, text=True, timeout=300)

        resultados.append({
            "reglas": reglas,
            "stdout": process.stdout,
            "stderr": process.stderr,
            "status": process.returncode
        })
    except Exception as e:
        resultados.append({
            "reglas": reglas,
            "error": str(e)
        })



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

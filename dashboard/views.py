import json
import os
import subprocess
import shlex
import uuid
import logging

from django.shortcuts import render, redirect
from django.conf import settings
from django.http import HttpResponse, JsonResponse, HttpResponseNotAllowed
from django.views.decorators.csrf import csrf_exempt, csrf_protect

from pymongo import MongoClient

from dashboard.grafo import generar_grafo_json
from dashboard.models import AlertaSuricata
from .tabla_direcciones import construir_json
from .models import NftRule

import subprocess, shlex, json


logger = logging.getLogger(__name__)
ttyd_processes = {}
TEMP_DATA = {}


def grafo(request):
    graph_data = generar_grafo_json()
    return render(request, "dashboard/grafo.html", {
        "graph_json": json.dumps(graph_data)
    })


def parse_nft_output(raw):
    tables = []
    current_table = None
    current_chain = None

    for line in raw.splitlines():
        line = line.strip()

        if line.startswith("table "):
            _, table_type, name, *_ = line.split()
            handle = line.split("# handle")[-1].strip() if "# handle" in line else None

            current_table = {
                "table_type": table_type,
                "name": name,
                "handle": handle,
                "chains": []
            }
            tables.append(current_table)
            continue

        if line.startswith("chain "):
            _, name, *_ = line.split()
            handle = line.split("# handle")[-1].strip() if "# handle" in line else None

            current_chain = {
                "name": name,
                "handle": handle,
                "type": None,
                "policy": None,
                "rules": []
            }
            current_table["chains"].append(current_chain)
            continue

        if line.startswith("type ") and current_chain:
            parts = line.split(";")
            first = parts[0].split()
            current_chain["type"] = first[1] if len(first) > 1 else None

            if "policy" in line:
                current_chain["policy"] = line.split("policy")[1].split(";")[0].strip()
            continue

        if "# handle" in line and current_chain:
            rule_text, _, handle = line.partition("# handle")
            current_chain["rules"].append({
                "line": rule_text.strip(),
                "handle": handle.strip()
            })

    return {"tables": tables}


def show_nft_rules(request):
    playbook = os.path.join(settings.BASE_DIR, "dashboard/ansible/get_nftable.yml")
    inventory = os.path.join(settings.BASE_DIR, "dashboard/ansible/hosts.ini")

    def get_raw_for_limit(limit_name):
        try:
            proc = subprocess.run(
                ["ansible-playbook", "-i", inventory, "--limit", limit_name, playbook],
                capture_output=True, text=True, check=True
            )
        except subprocess.CalledProcessError as e:
            print(f"Ansible playbook failed for limit {limit_name}:", e.stderr)
            return e.stderr
        
        print(f"Ansible output for limit {limit_name}:", proc.stdout)
        raw = ""
        for line in proc.stdout.splitlines():
            if line.strip().startswith('"msg":'):
                raw = line.split(":", 1)[1].strip().rstrip(",")
                raw = raw.strip('"').encode().decode("unicode_escape")
                break
        return raw
    

    raw_internal = get_raw_for_limit("interno")
    raw_external = get_raw_for_limit("externo")

    print("Raw Internal NFT Output:", raw_internal)
    print("Raw External NFT Output:", raw_external)

    nft_outputs = {
        "Reglas Internas": parse_nft_output(raw_internal),
        "Reglas Externas": parse_nft_output(raw_external)
    }
    return render(request, "dashboard/show_nft_rules.html", {
        "nft_outputs": nft_outputs
    })





def ips(request):
    client = MongoClient("mongodb://localhost:27017", replicaSet="rs0")
    db = client["ipv6_alerts"]
    collection_externo = db["alertas_suricata_externo"]
    collection_interno = db["alertas_suricata_interno"]

    pipeline = [
        {
            "$group": {
                "_id": {
                    "alert_type": "$alert_type",
                    "category": "$category",
                    "severity": "$severity",
                    "protocol": "$protocol",
                    "source": "$source",
                    "src_port": "$src_port",
                    "destination": "$destination",
                    "dest_port": "$dest_port",
                    "extra_info": "$extra_info",
                    "raw_msg": "$raw_msg"
                },
                "count": {"$sum": 1},
                "time": {"$max": "$time"}
            }
        }
    ]
    from datetime import datetime

    def aggregate_and_flatten(collection, router_label):
        docs = list(collection.aggregate(pipeline))
        result = []
        for d in docs:
            _id = d.get("_id") or {}
            row = dict(_id)  # copy grouped fields to top-level
            row["count"] = d.get("count", 0)
            row["time"] = d.get("time", [])
            row["router"] = router_label
            result.append(row)
        return result

    def normalize_time(val):
        if isinstance(val, datetime):
            return val
        if isinstance(val, str):
            try:
                return datetime.fromisoformat(val)
            except ValueError:
                return datetime.min
        return datetime.min

    alertas_externo = aggregate_and_flatten(collection_externo, "CPD-Externo1")
    alertas_interno = aggregate_and_flatten(collection_interno, "CPD-Interno1")

    alertas = alertas_externo + alertas_interno
    alertas.sort(key=lambda a: normalize_time(a.get("time")), reverse=True)


    return render(request, "dashboard/ips.html", {"alertas": alertas})

def nftable(request, temp_id=None):
    return render(request, "dashboard/form_nftable_rule.html", {
        "data": TEMP_DATA.get(temp_id, {})
    })


def tabla_direcciones(request):
    try:
        result = subprocess.run(
            ["python3", "dashboard/tabla_direcciones.py"],
            capture_output=True, text=True
        )

        salida = result.stdout[ result.stdout.find('{') : ]
        return JsonResponse(json.loads(salida), safe=False)

    except Exception as e:
        return JsonResponse({"error": str(e)})




ttyd_processes = {}  # Asegúrate de que existe a nivel global

@csrf_exempt
def launch_ttyd(request):
    if request.method != 'POST':
        return HttpResponse("Método no permitido", status=405)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        return HttpResponse("JSON inválido", status=400)

    telnet_port = data.get('port')
    if not telnet_port:
        return HttpResponse("No se envió el puerto", status=400)

    try:
        telnet_port = int(telnet_port)
    except ValueError:
        return HttpResponse("Puerto inválido", status=400)

    http_port = 10000 + telnet_port

    # Si ya existe un ttyd en ese puerto, lo reiniciamos
    proc = ttyd_processes.get(http_port)
    if proc:
        if proc.poll() is None:
            proc.terminate()
        del ttyd_processes[http_port]

    # Lanzar ttyd ligado a telnet
    cmd = f"ttyd --writable -p {http_port} telnet localhost {telnet_port}"

    try:
        ttyd_processes[http_port] = subprocess.Popen(shlex.split(cmd))
    except Exception as e:
        return HttpResponse(f"Error al lanzar ttyd: {str(e)}", status=500)

    return JsonResponse({"status": "ok", "http_port": http_port})



@csrf_protect
def form_submit_alert(request):
    if request.method == "POST":
        temp_id = str(uuid.uuid4())
        TEMP_DATA[temp_id] = request.POST.dict()
        return redirect(f"/nftable/{temp_id}/")


@csrf_exempt
def ejecutar_nftables(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    try:
        data = json.loads(request.body.decode("utf-8"))
        rule = data.get("rules")
        router = data.get("router", "")
        if not rule:
            return JsonResponse({"error": '"rules" field missing or empty'}, status=400)


    except json.JSONDecodeError:
        return JsonResponse({"error": "invalid JSON"}, status=400)

    playbook = os.path.join(settings.BASE_DIR, "dashboard/ansible/execute_nftable.yml")
    inventory = os.path.join(settings.BASE_DIR, "dashboard/ansible/hosts.ini")
    if router == "Externo":
        router_utilizado = "externo"
    else:
        router_utilizado = "interno"

    try:
        result = subprocess.run(
            [
                "ansible-playbook", "-i", inventory,
                "--limit", router_utilizado,
                playbook,
                "--extra-vars", json.dumps({"nft_rules": rule})
            ],
            capture_output=True,
            text=True,
            timeout=300
        )
        return JsonResponse({"stdout": result.stdout, "stderr": result.stderr})
        
    except Exception as e:
        return JsonResponse({"error": str(e)})


@csrf_exempt
def rule_timeout_deleted(request):
    if request.method != 'POST':
        return JsonResponse({"error": "POST required"}, status=400)

    try:
        data = json.loads(request.body)
        ids = data.get("rules_to_delete", [])
        deleted = NftRule.objects.filter(id__in=ids).delete()

        return JsonResponse({
            "status": "ok",
            "deleted_count": deleted[0]
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
def delete_rule(request, host, table_type, name, chain_name, handle):
    if request.method != "POST":
        return JsonResponse({'error': 'Método no permitido'}, status=405)

    try:
        playbook = os.path.join(settings.BASE_DIR, "dashboard/ansible/delete_nft_rule.yml")
        if host == "Reglas Internas":
            host = "interno"
        elif host == "Reglas Externas":
            host = "externo"
        subprocess.run(
            ["ansible-playbook", "-i", host, playbook,
             "--extra-vars", f"table_name={name} table_type={table_type} chain_name={chain_name} handle={handle}"],
            check=True
        )
        return JsonResponse({'success': True})

    except subprocess.CalledProcessError as e:
        return JsonResponse({'error': str(e)}, status=500)




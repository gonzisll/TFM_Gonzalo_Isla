import json

def generar_grafo_json():
    ruta_gns3 = "/home/gonzalo/tfm/ucm/ucm.gns3"

    with open(ruta_gns3) as f:
        data = json.load(f)

    nodes = data["topology"]["nodes"]
    links = data["topology"]["links"]

    ICONOS = {
        "router": "/static/images/router.png",
        "switch": "/static/images/network-hub.png",
        "pc": "/static/images/computer.png",
        "server": "https://cdn-icons-png.flaticon.com/512/4248/4248443.png",
        "cloud": "https://cdn-icons-png.flaticon.com/512/4144/4144427.png",
        "nat": "/static/images/networks.png",
        "ids": "/static/images/device_16.png",
        "attacker": "/static/images/Kali-dragon-icon.svg.png",
        "default": "https://cdn-icons-png.flaticon.com/512/565/565547.png"
    }

    def obtener_icono(tipo, nombre):
        t = (tipo or "").lower()
        n = (nombre or "").lower()

        if "kali" in n:
            return ICONOS["attacker"]
        if "ids" in n or "intrusion" in n:
            return ICONOS["ids"]
        if "nat" in n:
            return ICONOS["nat"]
        if n.startswith("fac-"):
            return ICONOS["switch"]
        if n.startswith("srv") or "srv" in n:
            return ICONOS["pc"]
        if "cloud" in n:
            return ICONOS["cloud"]

        return ICONOS["router"]

    # --- Posiciones fijas: define tu diccionario aquí ---
    posiciones_fijas = {
        "CPD": (500, 300),
        "Rectorado": (500, 0),
        "Fac-Informatica": (250, 300),
        "Fac-Farmacia": (250, 450),
        "Fac-Derecho-Somosaguas": (800, 450),
        "Fac-Fisica": (800, 300),
#        "NAT1": (600, 600),
#        "NAT2": (0, 400),
#        "NAT3": (250, 0),
#        "NAT4": (0, 100),
#        "Internet": (800, 600),
#        "Internet2": (800, 100),
        "SRV-1": (0, 600),
        "SRV-2": (0, 200),
        "SRV-3": (1200, 300),
        "SRV-4": (1200, 600),
        "SRV-5": (1200,0),
        "Kali-Externo": (1200, 200),
        "Kali-Interno": (0, 300),
        "IDS-CPD-Externo": (0, 0),
        "IDS-Rect-Externo": (250, 0),
        "IDS-CPD-Interno": (500, 600),
        "ISP1": (800, 200),
        "ISP2": (800, 0),


    }

    # Formato Cytoscape.js
    cy_nodes = []
    cy_edges = []
    nat_ids = set()

    for nodo in nodes:
        nodo_id = nodo["node_id"]
        nombre = nodo.get("name", nodo_id)
        tipo = nodo.get("node_type", "device")
        if "nat" in nombre.lower() or "nat" in tipo.lower():
            nat_ids.add(nodo_id)
            continue

        x, y = posiciones_fijas.get(nombre, (0.0, 0.0))  # Si no hay posición, lo pone en (0,0)

        cy_nodes.append({
            "data": {
                "id": nodo_id,
                "label": nombre,
                "image": obtener_icono(tipo, nombre)
            },
            "position": {"x": float(x), "y": float(y)}
        })

    for link in links:
        n1 = link["nodes"][0]["node_id"]
        n2 = link["nodes"][1]["node_id"]
        if n1 in nat_ids or n2 in nat_ids:
            continue
        cy_edges.append({
            "data": {"source": n1, "target": n2}
        })

    return {
        "elements": cy_nodes + cy_edges
    }

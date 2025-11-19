import json
import networkx as nx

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
        "ips": "/static/images/device_16.png",
        "attacker": "/static/images/Kali-dragon-icon.svg.png",
        "default": "https://cdn-icons-png.flaticon.com/512/565/565547.png"
    }

    def obtener_icono(tipo, nombre):
        t = (tipo or "").lower()
        n = (nombre or "").lower()

        if "kali" in n:
            return ICONOS["attacker"]
        if "ips" in n or "intrusion" in n:
            return ICONOS["ips"]
        if "nat" in n:
            return ICONOS["nat"]
        if n.startswith("fac-"):
            return ICONOS["switch"]
        if n.startswith("srv") or "srv" in n:
            return ICONOS["pc"]
        if "cloud" in n:
            return ICONOS["cloud"]

        return ICONOS["router"]

    # Construir grafo en networkx para calcular posiciones deterministas
    G = nx.Graph()
    for nodo in nodes:
        G.add_node(nodo["node_id"])
    for link in links:
        n1 = link["nodes"][0]["node_id"]
        n2 = link["nodes"][1]["node_id"]
        G.add_edge(n1, n2)

    # posiciones deterministas (cambiar seed si quiere otra distribución)
    pos = nx.spring_layout(G, seed=42, scale=1000)

    # Formato Cytoscape.js
    cy_nodes = []
    cy_edges = []

    for nodo in nodes:
        nodo_id = nodo["node_id"]
        nombre = nodo.get("name", nodo_id)
        tipo = nodo.get("node_type", "device")
        x, y = pos.get(nodo_id, (0.0, 0.0))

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

        cy_edges.append({
            "data": {"source": n1, "target": n2}
        })

    return {
        "elements": cy_nodes + cy_edges
    }

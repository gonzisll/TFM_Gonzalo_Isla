import subprocess
import re
import time
import os
import sys
import signal
import requests
import logging

NFT = "nft"
CHECK_INTERVAL = 1
INACTIVE_SECONDS = 10  # para pruebas rápidas
VERBOSE = True

TABLE_RE = re.compile(r"^\s*table\s+(\S+)\s+(\S+)")
CHAIN_RE = re.compile(r"^\s*chain\s+(\S+)")
HANDLE_RE = re.compile(r"handle\s+(\d+)\b")

running = True
# ahora trackeamos por (family, table, handle)
first_seen = {}

logging.basicConfig(level=logging.DEBUG if VERBOSE else logging.INFO,
                    format="%(asctime)s %(levelname)s: %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S")


def run_nft_list():
    try:
        p = subprocess.run([NFT, "-a", "list", "ruleset"], check=True, capture_output=True, text=True)
        return p.stdout.splitlines()
    except subprocess.CalledProcessError as e:
        logging.error("nft list ruleset failed: %s", e)
        return []


def find_last_rules_in_check_tables(lines):
    """
    Devuelve lista de tuplas (family, table_name, last_chain, last_handle, last_line)
    para cada tabla cuyo nombre contiene "_check".
    Se ignoran handles que pertenecen al encabezado de chain.
    """
    results = []
    current_table = None
    current_family = None
    buffer = []

    def flush_table():
        if current_table and "_check" in current_table:
            last_handle = None
            last_line = None
            last_chain = None
            for ln in buffer:
                m_chain = CHAIN_RE.match(ln)
                if m_chain:
                    # registrar la última chain vista; no tomar el handle de este encabezado
                    last_chain = m_chain.group(1)
                    continue
                # considerar handles en líneas que no son encabezados de chain (probables reglas)
                m_handle = HANDLE_RE.search(ln)
                if m_handle:
                    last_handle = int(m_handle.group(1))
                    last_line = ln.strip()
            if last_handle is not None:
                results.append((current_family, current_table, last_chain, last_handle, last_line))

    for ln in lines:
        m_table = TABLE_RE.match(ln)
        if m_table:
            # flush previous table block
            flush_table()
            current_family = m_table.group(1)
            current_table = m_table.group(2)
            buffer = []
            continue
        if current_table is not None:
            buffer.append(ln)
    # flush last table
    flush_table()
    return results

def delete_rule(family, table, chain, handle):
    cmd = [NFT, "delete", "rule"]
    if family:
        cmd.append(family)
    if table:
        cmd.append(table)
    if chain:
        cmd.append(chain)
    cmd.extend(["handle", str(handle)])
    try:
        logging.info("Ejecutando: %s", " ".join(cmd))
        subprocess.run(cmd, check=True, capture_output=True, text=True)

        # ---- POST al eliminar la regla ----
        try:
            url = "http://192.168.43.15:8000/rule_timeout_deleted" 
            payload = {
                "family": family,
                "table": table,
                "chain": chain,
                "handle": handle,
                "evento": "regla_eliminada"
            }
            requests.post(url, json=payload, timeout=2)
            logging.info("POST enviado a %s", url)
        except Exception as e:
            logging.error("Error enviando POST: %s", e)

    except subprocess.CalledProcessError as e:
        logging.error("Error al eliminar handle %s: %s", handle, (e.stderr or e.stdout or "").strip())


def handle_sig(signum, frame):
    global running
    logging.info("Señal recibida %s, saliendo...", signum)
    running = False


def main():
    if os.geteuid() != 0:
        logging.warning("No ejecutado como root; solo lectura por ahora.")

    signal.signal(signal.SIGINT, handle_sig)
    signal.signal(signal.SIGTERM, handle_sig)

    logging.info("Iniciando loop (CHECK_INTERVAL=%ds INACTIVE_SECONDS=%ds)", CHECK_INTERVAL, INACTIVE_SECONDS)

    while running:
        lines = run_nft_list()
        logging.debug("Salida de nft list ruleset:\n%s", "\n".join(lines))

        last_rules = find_last_rules_in_check_tables(lines)
        if not last_rules:
            logging.info("No se encontraron reglas en tablas *_check")
        else:
            for family, table, chain, handle, line in last_rules:
                key = (family, table, handle)
                ts = first_seen.get(key)
                age = int(time.time() - ts) if ts else None
                logging.info("Última regla en %s/%s (chain=%s handle=%s age=%s): %s",
                             family or "<none>", table, chain or "<none>", handle,
                             age if age is not None else "<new>", line)
                if key not in first_seen:
                    first_seen[key] = time.time()

                if age is not None and age >= INACTIVE_SECONDS:
                    logging.info("Handle %s supera INACTIVE_SECONDS (%ds) -> eliminar", handle, age)
                    delete_rule(family, table, chain, handle)
                    first_seen.pop(key, None)

        # limpiar first_seen que ya no existen
        seen_keys = {(fam, tbl, h) for (fam, tbl, _, h, _) in last_rules}
        for k in list(first_seen.keys()):
            if k not in seen_keys:
                logging.debug("Handle %s ya no aparece -> eliminar del tracking", k)
                first_seen.pop(k, None)

        for _ in range(int(CHECK_INTERVAL)):
            if not running:
                break
            time.sleep(0.5)

    logging.info("Terminado.")


if __name__ == "__main__":
    main()

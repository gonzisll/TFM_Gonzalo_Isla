import subprocess
import re
import time
import os
import sys
import signal
import logging
import threading
import json
from urllib import request, error

NFT = "nft"
CHECK_INTERVAL = 1
INACTIVE_SECONDS = 10
VERBOSE = True

TABLE_RE = re.compile(r"^\s*table\s+(\S+)\s+(\S+)")
CHAIN_RE = re.compile(r"^\s*chain\s+(\S+)")
HANDLE_RE = re.compile(r"handle\s+(\d+)\b")
COUNTER_RE = re.compile(r"counter\s+packets\s+(\d+)\s+bytes\s+(\d+)")

running = True

# tracking por (family, table, chain, handle)
first_seen = {}
last_counters = {}

logging.basicConfig(level=logging.DEBUG if VERBOSE else logging.INFO,
                    format="%(asctime)s %(levelname)s: %(message)s",
                    datefmt="%H:%M:%S : %d/%m/%Y")


def run_nft_list():
    try:
        p = subprocess.run([NFT, "-a", "list", "ruleset"], check=True, capture_output=True, text=True)
        return p.stdout.splitlines()
    except subprocess.CalledProcessError as e:
        logging.error("nft list ruleset failed: %s", e)
        return []


def find_block_rules_in_dup_table6(lines):
    """
    Encuentra todas las reglas (con handle) cuyos chains contengan '_dynamic'
    dentro de la tabla: table netdev dup_table6.
    Devuelve tuplas (family, table, chain, handle, packets, bytes, line).
    """
    results = []
    current_table = None
    current_family = None
    current_chain = None
    in_target_table = False

    for ln in lines:
        m_table = TABLE_RE.match(ln)
        if m_table:
            current_family = m_table.group(1)
            current_table = m_table.group(2)
            in_target_table = (current_family == "netdev" and current_table == "dup_table6")
            current_chain = None
            continue

        if not in_target_table:
            continue

        m_chain = CHAIN_RE.match(ln)
        if m_chain:
            current_chain = m_chain.group(1)
            continue

        m_handle = HANDLE_RE.search(ln)
        if m_handle and current_chain and ("_dynamic" in current_chain):
            handle = int(m_handle.group(1))
            m_counter = COUNTER_RE.search(ln)
            packets = int(m_counter.group(1)) if m_counter else None
            bytes_ = int(m_counter.group(2)) if m_counter else None
            results.append((current_family, current_table, current_chain, handle, packets, bytes_, ln.strip()))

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

        # POST al eliminar usando urllib
        try:
            url = "http://192.168.43.15:8000/rule_timeout_deleted"
            payload = {
                "family": family,
                "table": table,
                "chain": chain,
                "handle": handle,
                "evento": "regla_eliminada"
            }
            data = json.dumps(payload).encode("utf-8")
            req = request.Request(url, data=data, headers={'Content-Type': 'application/json'})
            with request.urlopen(req, timeout=2) as resp:
                logging.info("POST enviado a %s, status=%s", url, resp.status)
        except error.URLError as e:
            logging.error("Error enviando POST: %s", e)

    except subprocess.CalledProcessError as e:
        logging.error("Error al eliminar handle %s: %s", handle,
                      (e.stderr or e.stdout or "").strip())


def handle_sig(signum, frame):
    global running
    logging.info("Señal recibida %s, saliendo...", signum)
    running = False


def monitor_trace():
    global first_seen

    cmd = [NFT, "monitor", "trace"]
    logging.info("Iniciando nft monitor trace...")

    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
        for line in proc.stdout:
            if not running:
                break

            line = line.strip()
            logging.debug("[TRACE] %s", line)

            m = re.search(r"trace id \S+ (\S+) (\S+) (\S+) rule", line)
            if not m:
                continue

            family = m.group(1)
            table = m.group(2)
            chain = m.group(3)

            for (fam, tbl, ch, handle) in list(first_seen.keys()):
                if fam == family and tbl == table and ch == chain:
                    first_seen[(fam, tbl, ch, handle)] = time.time()
                    logging.info(f"TRACE MATCH → regla {(fam, tbl, ch, handle)} alcanzada → contador reiniciado")


def main():
    if os.geteuid() != 0:
        logging.warning("No ejecutado como root; probablemente no funcionará totalmente.")

    signal.signal(signal.SIGINT, handle_sig)
    signal.signal(signal.SIGTERM, handle_sig)

    t = threading.Thread(target=monitor_trace, daemon=True)
    t.start()

    logging.info("Iniciando loop principal (CHECK_INTERVAL=%ds, INACTIVE_SECONDS=%ds)",
                 CHECK_INTERVAL, INACTIVE_SECONDS)

    while running:
        lines = run_nft_list()
        logging.debug("Salida de nft list ruleset:\n%s", "\n".join(lines))

        block_rules = find_block_rules_in_dup_table6(lines)

        if not block_rules:
            logging.info("No se encontraron reglas con '_dynamic' en table netdev dup_table6")
        else:
            for family, table, chain, handle, packets, bytes_, line in block_rules:
                key = (family, table, chain, handle)
                ts = first_seen.get(key)
                age = int(time.time() - ts) if ts else None

                prev_pkts, prev_bytes = last_counters.get(key, (None, None))
                counters_changed = (
                    packets is not None and prev_pkts is not None and packets > prev_pkts
                ) or (
                    bytes_ is not None and prev_bytes is not None and bytes_ > prev_bytes
                )

                if counters_changed:
                    first_seen[key] = time.time()
                    age = 0
                    logging.info("Contadores suben (pkts %s→%s, bytes %s→%s) → reinicio contador",
                                 prev_pkts, packets, prev_bytes, bytes_)

                last_counters[key] = (packets, bytes_)

                logging.info("Regla en %s/%s (chain=%s handle=%s age=%s): %s",
                             family, table, chain, handle,
                             age if age is not None else "<new>", line)

                if key not in first_seen:
                    first_seen[key] = time.time()

                if age is not None and age >= INACTIVE_SECONDS:
                    logging.info("Handle %s supera timeout (%ds) → eliminar", handle, age)
                    delete_rule(family, table, chain, handle)
                    first_seen.pop(key, None)
                    last_counters.pop(key, None)

        seen_keys = {(fam, tbl, ch, h) for (fam, tbl, ch, h, *_) in block_rules}
        for k in list(first_seen.keys()):
            if k not in seen_keys:
                logging.debug("Handle %s ya no existe en ruleset → limpiado", k)
                first_seen.pop(k, None)
                last_counters.pop(k, None)

        for _ in range(int(CHECK_INTERVAL)):
            if not running:
                break
            time.sleep(1)

    logging.info("Terminado.")


if __name__ == "__main__":
    main()

function normalizeIPv6(ip) {
    if (!ip.includes(":")) return null;

    // Eliminar prefijo /64 si existe
    ip = ip.split("/")[0];

    const parts = ip.split("::");
    let head = parts[0] ? parts[0].split(":") : [];
    let tail = parts[1] ? parts[1].split(":") : [];

    // Número de bloques faltantes
    const missing = 8 - (head.length + tail.length);
    if (missing < 0) return null;

    const full = [
        ...head,
        ...Array(missing).fill("0"),
        ...tail
    ];

    return full
        .map(p => p.padStart(4, "0"))
        .join("");
}


document.addEventListener("DOMContentLoaded", () => {

  // --- WebSocket ---
  const socket = new WebSocket("ws://" + window.location.host + "/ws/alertas/");
  socket.onopen = () => console.log("🔌 Conectado al WebSocket");
  socket.onerror = (err) => console.error("❌ Error WS:", err);

  socket.onmessage = function(event) {
    const data = JSON.parse(event.data);
    const tbody = document.querySelector("table tbody");

    const row = document.createElement("tr");
    const cells = [
      data.router, data.count, data.time, data.alert_type, data.category, data.severity,
      data.source, data.src_port, data.destination,
      data.dest_port, data.extra_info
    ];
    for (const text of cells) {
      const td = document.createElement("td");
      td.textContent = text ?? "";
      row.appendChild(td);
    }

    const tdBtn = document.createElement("td");
    tdBtn.style.textAlign = "center";
    const btn = document.createElement("button");
    btn.className = "nft-btn";
    btn.type = "button";
    btn.textContent = "➕ NFT";
    btn.addEventListener("click", () => window.goToNFT(data));
    tdBtn.appendChild(btn);
    row.appendChild(tdBtn);

    tbody.appendChild(row);
  };

  // --- Ordenamiento ---
  const table = document.querySelector(".tabla-IDS");
  if (table) {
      const headers = table.querySelectorAll("th[data-column]");
      let sortStates = {};
      
      headers.forEach(header => {
          const column = header.getAttribute("data-column");
          sortStates[column] = "asc";
          header.style.cursor = "pointer";
          
          header.addEventListener("click", () => {
              const tbody = table.querySelector("tbody");
              const rows = Array.from(tbody.querySelectorAll("tr"));
              const isAsc = sortStates[column] === "asc";
              sortStates[column] = isAsc ? "desc" : "asc";

              rows.sort((a, b) => {
                let aCell = a.cells[column]?.textContent.trim() || "";
                let bCell = b.cells[column]?.textContent.trim() || "";

                // IPv6
                const aIPv6 = normalizeIPv6(aCell);
                const bIPv6 = normalizeIPv6(bCell);
                if (aIPv6 && bIPv6) {
                    return isAsc
                        ? aIPv6.localeCompare(bIPv6)
                        : bIPv6.localeCompare(aIPv6);
                }

                // Números
                let aNum = parseFloat(aCell.replace(/[^0-9.-]+/g, ""));
                let bNum = parseFloat(bCell.replace(/[^0-9.-]+/g, ""));
                if (!isNaN(aNum) && !isNaN(bNum)) {
                    return isAsc ? aNum - bNum : bNum - aNum;
                }

                // Texto
                const comparison = aCell.localeCompare(bCell, undefined, {
                    numeric: true,
                    sensitivity: "base"
                });
                return isAsc ? comparison : -comparison;
              });


              rows.forEach(row => tbody.appendChild(row));

              headers.forEach(h => {
                  const arrow = h.querySelector(".arrow");
                  if (arrow) arrow.style.opacity = "0.3";
              });
              const currentArrow = header.querySelector(".arrow");
              if (currentArrow) currentArrow.style.opacity = "1";
          });
      });
  }
});


document.getElementById("open-panel").addEventListener("click", () => {
  const panel = document.getElementById("direccionamiento-panel");
  const tablaDiv = document.getElementById("tabla-direccionamiento");

  // Si el panel ya está visible, lo cerramos (toggle)
  const visible = getComputedStyle(panel).display !== "none";
  if (visible) {
      panel.style.display = "none";
      return;
  }

  // Si no está visible, hacemos fetch y lo mostramos
  fetch("/tabla_direcciones/")
      .then(response => response.json())
      .then(data => {
          let html = `
              <table>
                  <thead>
                      <tr>
                          <th>Host</th>
                          <th>Interfaz</th>
                          <th>Dirección IP</th>
                      </tr>
                  </thead>
                  <tbody>
          `;

          for (const host in data) {
              const puertos = data[host].puertos;

              // Tomamos la primera dirección para inferir la red (por ejemplo, 2001:db8:abcd::/64)
              let primeraIP = Object.values(puertos)[0] || "";
              let red = "";
              if (primeraIP.includes("/")) {
                  const [base, prefijo] = primeraIP.split("/");
                  if (base.includes(":")) {
                      red = base.split("::")[0] + "::/" + prefijo;
                  } else {
                      // IPv4
                      const partes = base.split(".");
                      if (partes.length === 4) {
                          red = `${partes[0]}.${partes[1]}.${partes[2]}.0/${prefijo}`;
                      }
                  }
              }

              html += `
                  <tr class="host-row" data-host="${host}">
                      <td>${host}</td>
                      <td></td>
                      <td></td>
                  </tr>
              `;

              for (const interfaz in puertos) {
                  html += `
                      <tr class="interface-row host-${host}" style="display: table-row;">
                          <td></td>
                          <td>${interfaz}</td>
                          <td>${puertos[interfaz]}</td>
                      </tr>
                  `;
              }
          }

          html += "</tbody></table>";
          tablaDiv.innerHTML = html;
          panel.style.display = "block";
      })
      .catch(err => {
          console.error("Error en fetch:", err);
          alert("Error al obtener los datos de direccionamiento.");
      });
});

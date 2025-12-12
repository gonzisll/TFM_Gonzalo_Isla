document.addEventListener("DOMContentLoaded", () => {
    const panel = document.getElementById("direccionamiento-panel");
    const openBtn = document.getElementById("open-panel");

    openBtn.addEventListener("click", () => {
        panel.classList.toggle("open");
    });
});


document.addEventListener("DOMContentLoaded", () => {
  const socket = new WebSocket("ws://" + window.location.host + "/ws/alertas/");
  socket.onopen = () => console.log("🔌 Conectado al WebSocket");
  socket.onerror = (err) => console.error("❌ Error WS:", err);

  socket.onmessage = function(event) {
    const data = JSON.parse(event.data);
    const tbody = document.querySelector("table tbody");

    // build row elements safely instead of using innerHTML with unescaped JSON
    const row = document.createElement("tr");
    const cells = [
      data.router, data.count, data.time, data.alert_type, data.category, data.severity,
      data.protocol, data.source, data.src_port, data.destination,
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
});

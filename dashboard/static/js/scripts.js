document.addEventListener("DOMContentLoaded", () => {
    const panel = document.getElementById("direccionamiento-panel");
    const openBtn = document.getElementById("open-panel");

    openBtn.addEventListener("click", () => {
        panel.classList.toggle("open");
    });
});

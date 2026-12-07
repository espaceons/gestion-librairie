// static/js/app.js
document.addEventListener("DOMContentLoaded", function () {
    // Fermeture automatique des messages d'alerte après 5 secondes
    const alerts = document.querySelectorAll(".messages li");
    if (alerts.length > 0) {
        setTimeout(() => {
            alerts.forEach((el) => {
                el.style.transition = "opacity 0.3s ease";
                el.style.opacity = "0";
                setTimeout(() => el.remove(), 300);
            });
        }, 5000);
    }

    // Bascule du menu latéral (sidebar) sur écrans réduits
    const toggleBtn = document.getElementById("sidebarToggle");
    const sidebar = document.getElementById("dashSidebar");
    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener("click", function () {
            const isOpen = sidebar.classList.toggle("is-open");
            toggleBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
        });
    }
});
document.addEventListener("DOMContentLoaded", () => {
    // 1. Auto-ocultar mensajes flash (alertas) después de 4 segundos
    const alertas = document.querySelectorAll(".alert");
    alertas.forEach((alerta) => {
        setTimeout(() => {
            if (typeof bootstrap !== "undefined") {
                const bsAlert = bootstrap.Alert.getOrCreateInstance(alerta);
                bsAlert.close();
            }
        }, 4000);
    });

    // 2. Confirmación antes de cerrar (resolver) un ticket
    const formEstado = document.querySelector("form[action*='/estado']");
    if (formEstado) {
        formEstado.addEventListener("submit", (e) => {
            const selectEstado = formEstado.querySelector("select[name='estado']");
            if (selectEstado && selectEstado.value === "Resuelto") {
                const confirmar = confirm("¿Confirmas que deseas marcar este ticket como Resuelto?");
                if (!confirmar) {
                    e.preventDefault();
                }
            }
        });
    }
});

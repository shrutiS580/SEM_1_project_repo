document.addEventListener("DOMContentLoaded", () => {
  // Mobile sidebar drawer toggle
  const menuBtn = document.getElementById("sidebarToggle");
  const sidebar = document.getElementById("sidebar");
  const backdrop = document.getElementById("sidebarBackdrop");

  function closeSidebar() {
    sidebar?.classList.remove("open");
    backdrop?.classList.remove("open");
  }

  if (menuBtn && sidebar && backdrop) {
    menuBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
      backdrop.classList.toggle("open");
    });
    backdrop.addEventListener("click", closeSidebar);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closeSidebar();
        closeConfirmModal();
      }
    });
  }

  // Dismissible flash alerts
  document.querySelectorAll(".alert-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const alert = btn.closest(".alert");
      if (alert) alert.remove();
    });
  });

  // Reusable confirm modal for destructive POST forms
  const modal = document.getElementById("confirmModal");
  const modalTitle = document.getElementById("confirmModalTitle");
  const modalMessage = document.getElementById("confirmModalMessage");
  const modalConfirmBtn = document.getElementById("confirmModalSubmit");
  let pendingForm = null;

  function closeConfirmModal() {
    modal?.classList.remove("open");
    pendingForm = null;
  }

  document.querySelectorAll("[data-confirm-form]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      const form = btn.closest("form");
      if (!form || !modal) return;
      pendingForm = form;
      modalTitle.textContent = btn.getAttribute("data-confirm-title") || "Confirm Action";
      modalMessage.textContent = btn.getAttribute("data-confirm-message") || "Are you sure you want to proceed?";
      modalConfirmBtn.textContent = btn.getAttribute("data-confirm-label") || "Confirm";
      modalConfirmBtn.className = "btn " + (btn.getAttribute("data-confirm-btn-class") || "btn-danger-solid");
      modal.classList.add("open");
    });
  });

  modalConfirmBtn?.addEventListener("click", () => {
    if (pendingForm) {
      const f = pendingForm;
      closeConfirmModal();
      f.submit();
    }
  });

  document.querySelectorAll("[data-modal-close]").forEach((el) => {
    el.addEventListener("click", closeConfirmModal);
  });

  modal?.addEventListener("click", (e) => {
    if (e.target === modal) closeConfirmModal();
  });

  // Quick print button
  document.querySelectorAll("[data-print-page]").forEach((btn) => {
    btn.addEventListener("click", () => window.print());
  });
});

// Shared Chart.js palette matching MaintainIQ light-green aesthetic
window.MaintainIQCharts = {
  palette: {
    green: "#1b7a4e",
    greenLight: "#3eb079",
    teal: "#1f7a99",
    amber: "#d9822b",
    red: "#d64545",
    slate: "#8c9c94",
    mintBg: "rgba(27, 122, 78, 0.14)",
    tealBg: "rgba(31, 122, 153, 0.14)",
  },
  baseOptions: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: {
          color: "#3d5449",
          font: { family: "Plus Jakarta Sans, Inter, sans-serif", size: 12, weight: "600" },
          boxWidth: 12,
          padding: 14,
        },
      },
    },
  },
};

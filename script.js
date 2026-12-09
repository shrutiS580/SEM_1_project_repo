
document.addEventListener("DOMContentLoaded", function () {

    // ==============================
    // 1. SIDEBAR MENU
    // ==============================

    const sidebar = document.getElementById("sidebar");
    const menuToggle = document.getElementById("menuToggle");

    if (menuToggle && sidebar) {
        menuToggle.addEventListener("click", function () {
            sidebar.classList.toggle("active");
        });
    }

    // ==============================
    // 2. LOGOUT FUNCTION
    // ==============================

    const logout = document.getElementById("logout");

    if (logout) {
        logout.addEventListener("click", function (e) {
            e.preventDefault();

            if (confirm("Are you sure you want to logout?")) {
                window.location.href = "login.html";
            }
        });
    }

    // ==============================
    // 3. MACHINE DATA
    // ==============================

    let machines = JSON.parse(localStorage.getItem("machines")) || [
        {
            id: "M001",
            name: "CNC Machine",
            location: "Production Unit A",
            category: "Manufacturing",
            status: "Operational"
        },
        {
            id: "M002",
            name: "Hydraulic Press",
            location: "Production Unit B",
            category: "Press Machine",
            status: "Maintenance"
        },
        {
            id: "M003",
            name: "Lathe Machine",
            location: "Production Unit C",
            category: "Manufacturing",
            status: "Operational"
        },
        {
            id: "M004",
            name: "Drilling Machine",
            location: "Production Unit D",
            category: "Drilling",
            status: "Inactive"
        }
    ];

    function saveMachines() {
        localStorage.setItem("machines", JSON.stringify(machines));
    }

    // ==============================
    // 4. MACHINE TABLE
    // ==============================

    const machineTable = document.getElementById("machineTable");

    function displayMachines(data = machines) {

        if (!machineTable) return;

        machineTable.innerHTML = "";

        data.forEach(function (machine) {

            const row = document.createElement("tr");

            const values = [
                machine.id,
                machine.name,
                machine.location,
                machine.category,
                machine.status
            ];

            values.forEach(function (value, index) {
                const cell = document.createElement("td");

                if (index === 4) {
                    const status = document.createElement("span");
                    status.className = "status " + machine.status.toLowerCase();
                    status.textContent = machine.status;
                    cell.appendChild(status);
                } else {
                    cell.textContent = value;
                }

                row.appendChild(cell);
            });

            const actionCell = document.createElement("td");

            const deleteBtn = document.createElement("button");
            deleteBtn.textContent = "Delete";
            deleteBtn.className = "delete-btn";

            deleteBtn.addEventListener("click", function () {
                if (confirm("Delete this machine?")) {
                    machines = machines.filter(m => m.id !== machine.id);
                    saveMachines();
                    displayMachines();
                    updateStatistics();
                }
            });

            actionCell.appendChild(deleteBtn);
            row.appendChild(actionCell);

            machineTable.appendChild(row);
        });
    }

    // ==============================
    // 5. ADD MACHINE MODAL
    // ==============================

    const addMachineBtn = document.getElementById("addMachineBtn");
    const machineModal = document.getElementById("machineModal");
    const closeModal = document.getElementById("closeModal");
    const machineForm = document.getElementById("machineForm");

    if (addMachineBtn && machineModal) {
        addMachineBtn.addEventListener("click", function () {
            machineModal.style.display = "flex";
        });
    }

    if (closeModal && machineModal) {
        closeModal.addEventListener("click", function () {
            machineModal.style.display = "none";
        });
    }

    if (machineForm) {

        machineForm.addEventListener("submit", function (e) {

            e.preventDefault();

            const id = document.getElementById("machineId").value.trim();
            const name = document.getElementById("machineName").value.trim();
            const location = document.getElementById("machineLocation").value.trim();
            const category = document.getElementById("machineCategory").value;
            const status = document.getElementById("machineStatus").value;

            if (!id || !name || !location || !category || !status) {
                alert("Please fill all machine details.");
                return;
            }

            const exists = machines.some(machine => machine.id === id);

            if (exists) {
                alert("Machine ID already exists!");
                return;
            }

            machines.push({
                id,
                name,
                location,
                category,
                status
            });

            saveMachines();
            displayMachines();
            updateStatistics();

            machineForm.reset();
            machineModal.style.display = "none";

            alert("Machine added successfully!");
        });
    }

    // ==============================
    // 6. SEARCH MACHINES
    // ==============================

    const searchInput = document.getElementById("searchInput");

    if (searchInput) {
        searchInput.addEventListener("input", function () {

            const searchValue = this.value.toLowerCase();

            const filtered = machines.filter(machine =>
                machine.id.toLowerCase().includes(searchValue) ||
                machine.name.toLowerCase().includes(searchValue) ||
                machine.location.toLowerCase().includes(searchValue)
            );

            displayMachines(filtered);
        });
    }

    // ==============================
    // 7. FILTER MACHINE STATUS
    // ==============================

    const statusFilter = document.getElementById("statusFilter");

    if (statusFilter) {
        statusFilter.addEventListener("change", function () {

            const selectedStatus = this.value;

            const filtered = selectedStatus === "All"
                ? machines
                : machines.filter(machine =>
                    machine.status.toLowerCase() === selectedStatus.toLowerCase()
                );

            displayMachines(filtered);
        });
    }

    // ==============================
    // 8. DASHBOARD STATISTICS
    // ==============================

    function updateStatistics() {

        const total = machines.length;

        const operational = machines.filter(
            m => m.status === "Operational"
        ).length;

        const maintenance = machines.filter(
            m => m.status === "Maintenance"
        ).length;

        const inactive = machines.filter(
            m => m.status === "Inactive"
        ).length;

        const totalElement = document.getElementById("totalMachines");

        if (totalElement) totalElement.textContent = total;

        const operationalElement = document.getElementById("operationalMachines");
        if (operationalElement) operationalElement.textContent = operational;

        const maintenanceElement = document.getElementById("maintenanceMachines");
        if (maintenanceElement) maintenanceElement.textContent = maintenance;

        const inactiveElement = document.getElementById("inactiveMachines");
        if (inactiveElement) inactiveElement.textContent = inactive;
    }

    // ==============================
    // 9. NOTIFICATIONS
    // ==============================

    const notificationBtn = document.getElementById("notificationBtn");
    const notificationPanel = document.getElementById("notificationPanel");

    if (notificationBtn && notificationPanel) {
        notificationBtn.addEventListener("click", function () {
            notificationPanel.classList.toggle("show");
        });
    }

    // ==============================
    // 10. SIDEBAR NAVIGATION
    // ==============================

    document.querySelectorAll(".menu a").forEach(function (link) {

        link.addEventListener("click", function () {

            document.querySelectorAll(".menu a").forEach(function (item) {
                item.classList.remove("active");
            });

            this.classList.add("active");

            if (sidebar) {
                sidebar.classList.remove("active");
            }
        });
    });

    // ==============================
    // 11. INITIALIZE DASHBOARD
    // ==============================

    saveMachines();
    displayMachines();
    updateStatistics();

});

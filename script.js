
document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // 1. SIDEBAR
    // =====================================

    const sidebar = document.getElementById("sidebar");
    const menuToggle = document.getElementById("menuToggle");

    if (sidebar && menuToggle) {
        menuToggle.addEventListener("click", function () {
            sidebar.classList.toggle("active");
        });
    }

    // =====================================
    // 2. LOGOUT
    // =====================================

    const logout = document.querySelector(".logout") ||
                   document.getElementById("logout");

    if (logout) {
        logout.addEventListener("click", function (event) {
            event.preventDefault();

            if (confirm("Are you sure you want to logout?")) {
                window.location.href = "login.html";
            }
        });
    }

    // =====================================
    // 3. MACHINE DATA
    // =====================================

    function normalizeStatus(status) {

        const value = String(status || "").toLowerCase().trim();

        if (
            value === "operational" ||
            value === "running"
        ) {
            return "Operational";
        }

        if (
            value === "maintenance" ||
            value === "under maintenance"
        ) {
            return "Under Maintenance";
        }

        if (
            value === "inactive" ||
            value === "breakdown" ||
            value === "out of order"
        ) {
            return "Out of Order";
        }

        return status || "Operational";
    }

    // Convert older machine records into the new format
    function normalizeMachine(machine) {

        return {
            machineId: String(
                machine.machineId || machine.id || ""
            ),

            machineName: String(
                machine.machineName || machine.name || "Unnamed Machine"
            ),

            machineType: String(
                machine.machineType || machine.category || "Not specified"
            ),

            department: String(
                machine.department || machine.location || "Not specified"
            ),

            installationDate: String(
                machine.installationDate || ""
            ),

            machineStatus: normalizeStatus(
                machine.machineStatus || machine.status
            )
        };
    }

    function loadMachines() {

        try {
            const saved = localStorage.getItem("machines");

            if (!saved) {
                return [];
            }

            const data = JSON.parse(saved);

            if (!Array.isArray(data)) {
                console.error("Invalid machine data in Local Storage.");
                return [];
            }

            return data
                .filter(machine => machine && typeof machine === "object")
                .map(normalizeMachine);

        } catch (error) {
            console.error("Unable to load machines:", error);
            return [];
        }
    }

    let machines = loadMachines();

    function saveMachines() {
        localStorage.setItem(
            "machines",
            JSON.stringify(machines)
        );
    }

    // Save migrated records in the standard format
    saveMachines();

    // =====================================
    // 4. MACHINE TABLE
    // =====================================

    const machineTable = document.getElementById("machineTable");

    function displayMachines(data = machines) {

        if (!machineTable) return;

        machineTable.innerHTML = "";

        if (data.length === 0) {

            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 3;
            cell.textContent = "No machines registered yet.";
            cell.style.textAlign = "center";
            cell.style.padding = "25px";

            row.appendChild(cell);
            machineTable.appendChild(row);

            return;
        }

        data.forEach(function (machine) {

            const row = document.createElement("tr");

            // Machine ID
            const idCell = document.createElement("td");
            idCell.textContent = machine.machineId;

            // Machine Name
            const nameCell = document.createElement("td");
            nameCell.textContent = machine.machineName;

            // Machine Status
            const statusCell = document.createElement("td");

            const statusBadge = document.createElement("span");
            statusBadge.className =
                "status " +
                machine.machineStatus
                    .toLowerCase()
                    .replace(/\s+/g, "-");

            statusBadge.textContent = machine.machineStatus;

            statusCell.appendChild(statusBadge);

            row.appendChild(idCell);
            row.appendChild(nameCell);
            row.appendChild(statusCell);

            machineTable.appendChild(row);
        });
    }

    // =====================================
    // 5. ADD MACHINE FORM ON DASHBOARD
    // =====================================

    const machineForm = document.getElementById("machineForm");

    if (machineForm) {

        machineForm.addEventListener("submit", function (event) {

            event.preventDefault();

            const idInput = document.getElementById("machineId");
            const nameInput = document.getElementById("machineName");
            const statusInput = document.getElementById("machineStatus");

            if (!idInput || !nameInput || !statusInput) {
                return;
            }

            const id = idInput.value.trim();
            const name = nameInput.value.trim();
            const status = normalizeStatus(statusInput.value);

            if (!id || !name || !status) {
                alert("Please fill all machine details.");
                return;
            }

            // Check duplicate Machine ID
            const exists = machines.some(function (machine) {
                return machine.machineId.toLowerCase() ===
                       id.toLowerCase();
            });

            if (exists) {
                alert("Machine ID already exists!");
                return;
            }

            // Save using the same format as Add Machine page
            const newMachine = {
                machineId: id,
                machineName: name,
                machineType: "Not specified",
                department: "Not specified",
                installationDate: "",
                machineStatus: status
            };

            machines.push(newMachine);

            saveMachines();
            displayMachines();
            updateStatistics();

            machineForm.reset();

            alert("Machine added successfully!");
        });
    }

    // =====================================
    // 6. SEARCH MACHINES
    // =====================================

    const searchInput = document.getElementById("searchInput");

    function applyFilters() {

        const searchValue = searchInput
            ? searchInput.value.toLowerCase().trim()
            : "";

        const statusFilter = document.getElementById("statusFilter");

        const selectedStatus = statusFilter
            ? statusFilter.value
            : "All";

        const filtered = machines.filter(function (machine) {

            const matchesSearch =
                machine.machineId.toLowerCase().includes(searchValue) ||
                machine.machineName.toLowerCase().includes(searchValue) ||
                machine.machineType.toLowerCase().includes(searchValue) ||
                machine.department.toLowerCase().includes(searchValue);

            const matchesStatus =
                selectedStatus === "All" ||
                normalizeStatus(selectedStatus) === machine.machineStatus;

            return matchesSearch && matchesStatus;
        });

        displayMachines(filtered);
    }

    if (searchInput) {
        searchInput.addEventListener("input", applyFilters);
    }

    const statusFilter = document.getElementById("statusFilter");

    if (statusFilter) {
        statusFilter.addEventListener("change", applyFilters);
    }

    // =====================================
    // 7. DASHBOARD STATISTICS
    // =====================================

    function updateStatistics() {

        const total = machines.length;

        const operational = machines.filter(function (machine) {
            return machine.machineStatus === "Operational";
        }).length;

        const maintenance = machines.filter(function (machine) {
            return machine.machineStatus === "Under Maintenance";
        }).length;

        const outOfOrder = machines.filter(function (machine) {
            return machine.machineStatus === "Out of Order";
        }).length;

        const totalElement =
            document.getElementById("totalMachines");

        const maintenanceElement =
            document.getElementById("machinesUnderMaintenance");

        const operationalElement =
            document.getElementById("operationalMachines");

        const inactiveElement =
            document.getElementById("inactiveMachines");

        if (totalElement) {
            totalElement.textContent = total;
        }

        if (maintenanceElement) {
            maintenanceElement.textContent = maintenance;
        }

        if (operationalElement) {
            operationalElement.textContent = operational;
        }

        if (inactiveElement) {
            inactiveElement.textContent = outOfOrder;
        }
    }

    // =====================================
    // 8. NOTIFICATIONS
    // =====================================

    const notificationBtn =
        document.getElementById("notificationBtn");

    const notificationPanel =
        document.getElementById("notificationPanel");

    if (notificationBtn && notificationPanel) {

        notificationBtn.addEventListener("click", function () {
            notificationPanel.classList.toggle("show");
        });
    }

    // =====================================
    // 9. SIDEBAR NAVIGATION
    // =====================================

    document.querySelectorAll(".sidebar-nav a, .sidebar-bottom a")
        .forEach(function (link) {

            link.addEventListener("click", function () {

                document.querySelectorAll(
                    ".sidebar-nav a, .sidebar-bottom a"
                ).forEach(function (item) {
                    item.classList.remove("active");
                });

                this.classList.add("active");

                if (sidebar) {
                    sidebar.classList.remove("active");
                }
            });
        });

    // =====================================
    // 10. INITIALIZE DASHBOARD
    // =====================================

    displayMachines();
    updateStatistics();

    console.log("MaintainIQ Dashboard loaded.");
    console.log("Saved machines:", machines);

});

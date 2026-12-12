
document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // LOCAL STORAGE HELPERS
    // =====================================

    function readStorage(key) {
        try {
            const value = JSON.parse(localStorage.getItem(key) || "[]");
            return Array.isArray(value) ? value : [];
        } catch (error) {
            console.error("Storage error:", key, error);
            return [];
        }
    }

    function saveStorage(key, data) {
        localStorage.setItem(key, JSON.stringify(data));
    }

    // =====================================
    // MACHINE DATA
    // =====================================

    function normalizeStatus(status) {
        const value = String(status || "").toLowerCase().trim();

        if (value === "running" || value === "operational") {
            return "Running";
        }

        if (value === "maintenance" || value === "under maintenance") {
            return "Maintenance";
        }

        if (
            value === "breakdown" ||
            value === "inactive" ||
            value === "out of order"
        ) {
            return "Breakdown";
        }

        return status || "Running";
    }

    function normalizeMachine(machine) {
        return {
            ...machine,
            machineId: String(machine.machineId || machine.id || ""),
            machineName: String(machine.machineName || machine.name || "Unnamed Machine"),
            machineType: String(machine.machineType || machine.category || "Not specified"),
            department: String(machine.department || machine.location || "Not specified"),
            installationDate: String(machine.installationDate || ""),
            machineStatus: normalizeStatus(machine.machineStatus || machine.status)
        };
    }

    let machines = readStorage("machines").map(normalizeMachine);
    saveStorage("machines", machines);

    let assignments = readStorage("assignments");

    // Support an older storage key if one exists.
    if (assignments.length === 0) {
        assignments = readStorage("workAssignments");
    }

    // =====================================
    // MACHINE TABLE
    // =====================================

    const machineTable = document.getElementById("machineTable");

    function displayMachines() {
        if (!machineTable) return;

        machineTable.innerHTML = "";

        if (machines.length === 0) {
            machineTable.innerHTML =
                '<tr><td colspan="3" class="empty-row">No machines registered yet.</td></tr>';
            return;
        }

        machines.forEach(machine => {
            const row = document.createElement("tr");

            const idCell = document.createElement("td");
            idCell.textContent = machine.machineId;

            const nameCell = document.createElement("td");
            nameCell.textContent = machine.machineName;

            const statusCell = document.createElement("td");
            const badge = document.createElement("span");
            badge.className = "status-badge";

            if (machine.machineStatus === "Maintenance") {
                badge.classList.add("maintenance");
            } else if (machine.machineStatus === "Breakdown") {
                badge.classList.add("breakdown");
            }

            badge.textContent = machine.machineStatus;
            statusCell.appendChild(badge);

            row.append(idCell, nameCell, statusCell);
            machineTable.appendChild(row);
        });
    }

    // =====================================
    // ADD MACHINE
    // =====================================

    const machineForm = document.getElementById("machineForm");

    if (machineForm) {
        machineForm.addEventListener("submit", function (event) {
            event.preventDefault();

            const id = document.getElementById("machineId").value.trim();
            const name = document.getElementById("machineName").value.trim();
            const status = normalizeStatus(
                document.getElementById("machineStatus").value
            );

            if (!id || !name) {
                alert("Please enter the Machine ID and Machine Name.");
                return;
            }

            const duplicate = machines.some(machine =>
                machine.machineId.toLowerCase() === id.toLowerCase()
            );

            if (duplicate) {
                alert("This Machine ID already exists!");
                return;
            }

            const newMachine = {
                machineId: id,
                machineName: name,
                machineType: "Not specified",
                department: "Not specified",
                installationDate: "",
                machineStatus: status,
                createdAt: new Date().toISOString()
            };

            machines.push(newMachine);
            saveStorage("machines", machines);

            displayMachines();
            updateStatistics();
            updateMachineDropdown();
            updateNotifications();

            machineForm.reset();

            alert("Machine added successfully!");
        });
    }

    // =====================================
    // MACHINE DROPDOWN
    // =====================================

    const assignMachine = document.getElementById("assignMachine");

    function updateMachineDropdown() {
        if (!assignMachine) return;

        const previousValue = assignMachine.value;

        assignMachine.innerHTML =
            '<option value="">Choose a machine</option>';

        machines.forEach(machine => {
            const option = document.createElement("option");
            option.value = machine.machineId;
            option.textContent =
                machine.machineId + " - " + machine.machineName;

            assignMachine.appendChild(option);
        });

        if (machines.some(machine => machine.machineId === previousValue)) {
            assignMachine.value = previousValue;
        }
    }

    // =====================================
    // WORK ASSIGNMENTS
    // =====================================

    const assignmentForm = document.getElementById("assignmentForm");
    const assignmentTable = document.getElementById("assignmentTable");

    function displayAssignments(searchTerm = "") {
        if (!assignmentTable) return;

        assignmentTable.innerHTML = "";

        const filtered = assignments.filter(task => {
            const text = [
                task.machineName,
                task.machineId,
                task.technician,
                task.technicianEmail,
                task.description,
                task.priority,
                task.status
            ].join(" ").toLowerCase();

            return text.includes(searchTerm.toLowerCase());
        });

        if (filtered.length === 0) {
            assignmentTable.innerHTML =
                '<tr><td colspan="6" class="empty-row">No work assignments found.</td></tr>';
            return;
        }

        filtered.forEach(task => {
            const row = document.createElement("tr");

            const machineCell = document.createElement("td");
            machineCell.textContent =
                task.machineName || task.machineId || "Unknown Machine";

            const technicianCell = document.createElement("td");
            technicianCell.textContent =
                task.technician || task.technicianEmail || "Not assigned";

            const descriptionCell = document.createElement("td");
            descriptionCell.textContent = task.description || "No description";

            const priorityCell = document.createElement("td");
            priorityCell.textContent = task.priority || "Medium";

            const dueDateCell = document.createElement("td");
            dueDateCell.textContent = task.dueDate || "Not set";

            const statusCell = document.createElement("td");
            const badge = document.createElement("span");
            badge.className = "status-badge";

            const status = task.status || "Pending";
            badge.textContent = status;

            if (status.toLowerCase() === "completed") {
                badge.classList.add("completed");
            } else if (status.toLowerCase() === "in progress") {
                badge.classList.add("maintenance");
            }

            statusCell.appendChild(badge);

            row.append(
                machineCell,
                technicianCell,
                descriptionCell,
                priorityCell,
                dueDateCell,
                statusCell
            );

            assignmentTable.appendChild(row);
        });
    }

    if (assignmentForm) {
        assignmentForm.addEventListener("submit", function (event) {
            event.preventDefault();

            const machineId = assignMachine.value;
            const technicianEmail =
                document.getElementById("technicianEmail").value;
            const description =
                document.getElementById("workDescription").value.trim();
            const priority =
                document.getElementById("priority").value;
            const dueDate =
                document.getElementById("dueDate").value;

            const machine = machines.find(item => item.machineId === machineId);

            if (!machine || !technicianEmail || !description || !dueDate) {
                alert("Please complete all work assignment details.");
                return;
            }

            const task = {
                id: Date.now(),
                machineId: machine.machineId,
                machineName: machine.machineName,
                technician: technicianEmail,
                technicianEmail: technicianEmail,
                description: description,
                priority: priority,
                dueDate: dueDate,
                status: "Pending",
                createdAt: new Date().toISOString()
            };

            assignments.push(task);

            saveStorage("assignments", assignments);
            saveStorage("workAssignments", assignments);

            displayAssignments();
            updateStatistics();
            updateNotifications();

            assignmentForm.reset();

            alert("Work assigned successfully!");
        });
    }

    // =====================================
    // SEARCH WORK
    // =====================================

    const searchWork = document.getElementById("searchWork");

    if (searchWork) {
        searchWork.addEventListener("input", function () {
            displayAssignments(this.value.trim());
        });
    }

    // =====================================
    // DASHBOARD STATISTICS
    // =====================================

    function updateStatistics() {
        const pending = assignments.filter(task =>
            !["completed", "complete"].includes(
                String(task.status || "Pending").toLowerCase()
            )
        ).length;

        const completed = assignments.filter(task =>
            ["completed", "complete"].includes(
                String(task.status || "").toLowerCase()
            )
        ).length;

        const highPriority = assignments.filter(task =>
            String(task.priority || "").toLowerCase() === "high" &&
            !["completed", "complete"].includes(
                String(task.status || "").toLowerCase()
            )
        ).length;

        const maintenance = machines.filter(machine =>
            machine.machineStatus === "Maintenance"
        ).length;

        const values = {
            totalMachines: machines.length,
            assignedTasks: pending,
            completedTasks: completed,
            highPriority: highPriority,
            activeTechnicians: 3,
            machinesUnderMaintenance: maintenance
        };

        Object.entries(values).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) element.textContent = value;
        });
    }

    // =====================================
    // NOTIFICATIONS
    // =====================================

    const notificationBtn = document.getElementById("notificationBtn");
    const notificationPanel = document.getElementById("notificationPanel");
    const notificationCount = document.getElementById("notificationCount");
    const notificationList = document.getElementById("notificationList");
    const clearNotifications = document.getElementById("clearNotifications");

    function updateNotifications() {
        if (!notificationList || !notificationCount) return;

        const notifications = [];

        machines.forEach(machine => {
            if (machine.machineStatus === "Breakdown") {
                notifications.push({
                    type: "danger",
                    icon: "fa-triangle-exclamation",
                    title: "Machine Breakdown",
                    message: machine.machineName + " (" + machine.machineId + ") needs attention."
                });
            }

            if (machine.machineStatus === "Maintenance") {
                notifications.push({
                    type: "warning",
                    icon: "fa-screwdriver-wrench",
                    title: "Maintenance Required",
                    message: machine.machineName + " (" + machine.machineId + ") is under maintenance."
                });
            }
        });

        assignments.forEach(task => {
            const isCompleted =
                ["completed", "complete"].includes(
                    String(task.status || "").toLowerCase()
                );

            if (String(task.priority || "").toLowerCase() === "high" && !isCompleted) {
                notifications.push({
                    type: "danger",
                    icon: "fa-flag",
                    title: "High Priority Work",
                    message: (task.machineName || task.machineId) +
                        " — " + (task.description || "Maintenance task")
                });
            }
        });

        notificationCount.textContent = notifications.length;
        notificationCount.style.display =
            notifications.length ? "grid" : "none";

        notificationList.innerHTML = "";

        if (notifications.length === 0) {
            notificationList.innerHTML =
                '<p class="empty-notification">No notifications available.</p>';
            return;
        }

        notifications.forEach(item => {
            const row = document.createElement("div");
            row.className = "notification-item";

            const icon = document.createElement("div");
            icon.className = "notification-icon";
            if (item.type === "danger") icon.classList.add("danger");

            const iconElement = document.createElement("i");
            iconElement.className = "fa-solid " + item.icon;
            icon.appendChild(iconElement);

            const content = document.createElement("div");

            const title = document.createElement("strong");
            title.textContent = item.title;

            const message = document.createElement("p");
            message.textContent = item.message;

            content.append(title, message);
            row.append(icon, content);
            notificationList.appendChild(row);
        });
    }

    if (notificationBtn && notificationPanel) {
        notificationBtn.addEventListener("click", function (event) {
            event.stopPropagation();

            notificationPanel.classList.toggle("show");

            notificationBtn.setAttribute(
                "aria-expanded",
                notificationPanel.classList.contains("show") ? "true" : "false"
            );
        });

        document.addEventListener("click", function (event) {
            if (!notificationPanel.contains(event.target) &&
                !notificationBtn.contains(event.target)) {
                notificationPanel.classList.remove("show");
                notificationBtn.setAttribute("aria-expanded", "false");
            }
        });
    }

    if (clearNotifications) {
        clearNotifications.addEventListener("click", function () {
            if (notificationList) {
                notificationList.innerHTML =
                    '<p class="empty-notification">Notifications cleared from this view.</p>';
            }

            if (notificationCount) {
                notificationCount.textContent = "0";
                notificationCount.style.display = "none";
            }
        });
    }

    // =====================================
    // LOGOUT
    // =====================================

    const logout = document.querySelector(".logout");

    if (logout) {
        logout.addEventListener("click", function (event) {
            event.preventDefault();

            if (confirm("Are you sure you want to logout?")) {
                window.location.href = "login.html";
            }
        });
    }

    // =====================================
    // SIDEBAR NAVIGATION
    // =====================================

    document.querySelectorAll(".sidebar-nav a").forEach(link => {
        link.addEventListener("click", function () {
            if (this.getAttribute("href").startsWith("#")) {
                document.querySelectorAll(".sidebar-nav a").forEach(item => {
                    item.classList.remove("active");
                });

                this.classList.add("active");
            }
        });
    });

    // =====================================
    // INITIALIZE DASHBOARD
    // =====================================

    displayMachines();
    updateMachineDropdown();
    displayAssignments();
    updateStatistics();
    updateNotifications();

    console.log("MaintainIQ Dashboard loaded successfully.");

});


/* =====================================================
   MAINTAINIQ - ADMIN DASHBOARD JAVASCRIPT
   Storage: Browser Local Storage
===================================================== */

document.addEventListener("DOMContentLoaded", function () {

    /* -------------------------------------------------
       1. STORAGE FUNCTIONS
    ------------------------------------------------- */

    function getStorageData(key) {
        try {
            const data = JSON.parse(localStorage.getItem(key));
            return Array.isArray(data) ? data : [];
        } catch (error) {
            console.error("Error reading " + key, error);
            return [];
        }
    }

    function saveStorageData(key, data) {
        localStorage.setItem(key, JSON.stringify(data));
    }

    function normalizeStatus(status) {
        const value = String(status || "Running").toLowerCase();

        if (value.includes("maintenance")) return "Maintenance";
        if (value.includes("breakdown") ||
            value.includes("inactive") ||
            value.includes("out of order")) {
            return "Breakdown";
        }

        return "Running";
    }

    function normalizeMachine(machine) {
        return {
            machineId: machine.machineId || machine.id || "",
            machineName: machine.machineName || machine.name || "",
            machineType: machine.machineType || machine.category || "Not specified",
            department: machine.department || machine.location || "Not specified",
            installationDate: machine.installationDate || "",
            machineStatus: normalizeStatus(
                machine.machineStatus || machine.status
            )
        };
    }

    function getMachines() {
        const machines = getStorageData("machines").map(normalizeMachine);
        saveStorageData("machines", machines);
        return machines;
    }

    function getAssignments() {
        // Also supports the earlier workAssignments storage key.
        let assignments = getStorageData("assignments");

        if (assignments.length === 0) {
            assignments = getStorageData("workAssignments");
        }

        return assignments;
    }


    /* -------------------------------------------------
       2. SUCCESS / ERROR MESSAGE
    ------------------------------------------------- */

    function showMessage(element, message, type) {
        if (!element) return;

        element.textContent = message;
        element.style.display = "block";
        element.style.padding = "12px";
        element.style.marginTop = "12px";
        element.style.borderRadius = "8px";
        element.style.fontWeight = "600";

        if (type === "success") {
            element.style.color = "#166534";
            element.style.backgroundColor = "#dcfce7";
        } else {
            element.style.color = "#991b1b";
            element.style.backgroundColor = "#fee2e2";
        }
    }


    /* -------------------------------------------------
       3. MACHINE TABLE
    ------------------------------------------------- */

    const machineTable = document.getElementById("machineTable");

    function displayMachines() {
        if (!machineTable) return;

        const machines = getMachines();
        machineTable.innerHTML = "";

        if (machines.length === 0) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 3;
            cell.textContent = "No machines registered yet.";
            cell.style.textAlign = "center";
            cell.style.padding = "20px";

            row.appendChild(cell);
            machineTable.appendChild(row);

        } else {
            machines.forEach(function (machine) {
                const row = document.createElement("tr");

                const idCell = document.createElement("td");
                idCell.textContent = machine.machineId;

                const nameCell = document.createElement("td");
                nameCell.textContent = machine.machineName;

                const statusCell = document.createElement("td");
                statusCell.textContent = machine.machineStatus;

                row.appendChild(idCell);
                row.appendChild(nameCell);
                row.appendChild(statusCell);

                machineTable.appendChild(row);
            });
        }

        updateMachineDropdown();
        updateStatistics();
    }


    /* -------------------------------------------------
       4. ADD MACHINE FROM ADMIN DASHBOARD
    ------------------------------------------------- */

    const machineForm = document.getElementById("machineForm");

    if (machineForm) {

        let messageElement = document.getElementById("adminMachineMessage");

        if (!messageElement) {
            messageElement = document.createElement("div");
            messageElement.id = "adminMachineMessage";
            messageElement.style.display = "none";
            machineForm.insertAdjacentElement("afterend", messageElement);
        }

        machineForm.addEventListener("submit", function (event) {
            event.preventDefault();

            const machineId = document.getElementById("machineId").value.trim();
            const machineName = document.getElementById("machineName").value.trim();
            const machineStatus = document.getElementById("machineStatus").value;

            if (!machineId || !machineName) {
                showMessage(
                    messageElement,
                    "Please enter Machine ID and Machine Name.",
                    "error"
                );
                return;
            }

            const machines = getMachines();

            const duplicate = machines.some(function (machine) {
                return machine.machineId.toLowerCase() === machineId.toLowerCase();
            });

            if (duplicate) {
                showMessage(
                    messageElement,
                    "This Machine ID already exists. Please use another ID.",
                    "error"
                );
                return;
            }

            const newMachine = {
                machineId: machineId,
                machineName: machineName,
                machineType: "Not specified",
                department: "Not specified",
                installationDate: "",
                machineStatus: normalizeStatus(machineStatus)
            };

            machines.push(newMachine);
            saveStorageData("machines", machines);

            displayMachines();

            machineForm.reset();

            showMessage(
                messageElement,
                "Machine added successfully!",
                "success"
            );
        });
    }


    /* -------------------------------------------------
       5. MACHINE DROPDOWN FOR WORK ASSIGNMENT
    ------------------------------------------------- */

    const assignMachine = document.getElementById("assignMachine");

    function updateMachineDropdown() {
        if (!assignMachine) return;

        const selectedValue = assignMachine.value;
        const machines = getMachines();

        assignMachine.innerHTML = "";

        const defaultOption = document.createElement("option");
        defaultOption.value = "";
        defaultOption.textContent = "Choose a machine";
        assignMachine.appendChild(defaultOption);

        machines.forEach(function (machine) {
            const option = document.createElement("option");

            option.value = machine.machineId;
            option.textContent =
                machine.machineId + " - " + machine.machineName;

            assignMachine.appendChild(option);
        });

        if (machines.some(machine => machine.machineId === selectedValue)) {
            assignMachine.value = selectedValue;
        }
    }


    /* -------------------------------------------------
       6. ASSIGN WORK TO TECHNICIAN
    ------------------------------------------------- */

    const assignmentForm = document.getElementById("assignmentForm");
    const assignmentTable = document.getElementById("assignmentTable");

    function displayAssignments() {
        if (!assignmentTable) return;

        const assignments = getAssignments();

        assignmentTable.innerHTML = "";

        if (assignments.length === 0) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 6;
            cell.textContent = "No work assignments available.";
            cell.style.textAlign = "center";
            cell.style.padding = "20px";

            row.appendChild(cell);
            assignmentTable.appendChild(row);
            updateStatistics();
            return;
        }

        assignments.forEach(function (assignment) {
            const row = document.createElement("tr");

            const values = [
                assignment.machineName ||
                    assignment.machineId ||
                    assignment.machine ||
                    "Not specified",

                assignment.technicianEmail ||
                    assignment.technician ||
                    "Not assigned",

                assignment.workDescription ||
                    assignment.description ||
                    "Not specified",

                assignment.priority || "Medium",

                assignment.dueDate || "Not specified",

                assignment.status || "Pending"
            ];

            values.forEach(function (value) {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            assignmentTable.appendChild(row);
        });

        updateStatistics();
    }


    if (assignmentForm) {

        let assignmentMessage = document.getElementById("assignmentMessage");

        if (!assignmentMessage) {
            assignmentMessage = document.createElement("div");
            assignmentMessage.id = "assignmentMessage";
            assignmentMessage.style.display = "none";
            assignmentForm.insertAdjacentElement("afterend", assignmentMessage);
        }

        assignmentForm.addEventListener("submit", function (event) {
            event.preventDefault();

            const machineId = document.getElementById("assignMachine").value;
            const technicianEmail = document.getElementById("technicianEmail").value;
            const workDescription =
                document.getElementById("workDescription").value.trim();
            const priority = document.getElementById("priority").value;
            const dueDate = document.getElementById("dueDate").value;

            if (!machineId || !technicianEmail ||
                !workDescription || !dueDate) {

                showMessage(
                    assignmentMessage,
                    "Please fill in all work assignment details.",
                    "error"
                );
                return;
            }

            const machines = getMachines();

            const selectedMachine = machines.find(function (machine) {
                return machine.machineId === machineId;
            });

            if (!selectedMachine) {
                showMessage(
                    assignmentMessage,
                    "Please select a valid machine.",
                    "error"
                );
                return;
            }

            const assignments = getAssignments();

            const newAssignment = {
                id: "TASK-" + Date.now(),
                machineId: selectedMachine.machineId,
                machineName: selectedMachine.machineName,
                technicianEmail: technicianEmail,
                workDescription: workDescription,
                priority: priority,
                dueDate: dueDate,
                status: "Pending",
                createdAt: new Date().toISOString()
            };

            assignments.push(newAssignment);

            saveStorageData("assignments", assignments);

            displayAssignments();

            assignmentForm.reset();

            showMessage(
                assignmentMessage,
                "Work assigned successfully!",
                "success"
            );
        });
    }


    /* -------------------------------------------------
       7. DASHBOARD STATISTICS
    ------------------------------------------------- */

    function updateStatistics() {
        const machines = getMachines();
        const assignments = getAssignments();

        const totalMachines = document.getElementById("totalMachines");
        const assignedTasks = document.getElementById("assignedTasks");
        const completedTasks = document.getElementById("completedTasks");
        const highPriority = document.getElementById("highPriority");
        const maintenanceCount =
            document.getElementById("machinesUnderMaintenance");

        if (totalMachines) {
            totalMachines.textContent = machines.length;
        }

        if (assignedTasks) {
            assignedTasks.textContent = assignments.length;
        }

        if (completedTasks) {
            const completed = assignments.filter(function (task) {
                return String(task.status || "").toLowerCase() === "completed";
            }).length;

            completedTasks.textContent = completed;
        }

        if (highPriority) {
            const high = assignments.filter(function (task) {
                return String(task.priority || "").toLowerCase() === "high";
            }).length;

            highPriority.textContent = high;
        }

        if (maintenanceCount) {
            const maintenance = machines.filter(function (machine) {
                return machine.machineStatus === "Maintenance";
            }).length;

            maintenanceCount.textContent = maintenance;
        }

        const activeTechnicians =
            document.getElementById("activeTechnicians");

        const technicianSelect =
            document.getElementById("technicianEmail");

        if (activeTechnicians && technicianSelect) {
            const count = Array.from(technicianSelect.options).filter(
                option => option.value.trim() !== ""
            ).length;

            activeTechnicians.textContent = count;
        }
    }


    /* -------------------------------------------------
       8. SEARCH WORK ASSIGNMENTS
    ------------------------------------------------- */

    const searchWork = document.getElementById("searchWork");

    if (searchWork && assignmentTable) {
        searchWork.addEventListener("input", function () {
            const searchValue = this.value.toLowerCase().trim();
            const rows = assignmentTable.querySelectorAll("tr");

            rows.forEach(function (row) {
                const rowText = row.textContent.toLowerCase();

                row.style.display =
                    rowText.includes(searchValue) ? "" : "none";
            });
        });
    }


    /* -------------------------------------------------
       9. SIDEBAR ACTIVE LINK
    ------------------------------------------------- */

    const navLinks = document.querySelectorAll(".sidebar-nav .nav-link");

    navLinks.forEach(function (link) {
        link.addEventListener("click", function () {
            if (this.classList.contains("logout")) return;

            navLinks.forEach(function (item) {
                item.classList.remove("active");
            });

            this.classList.add("active");
        });
    });


    /* -------------------------------------------------
       10. LOGOUT
    ------------------------------------------------- */

    const logoutLinks = document.querySelectorAll(".logout");

    logoutLinks.forEach(function (link) {
        link.addEventListener("click", function (event) {
            event.preventDefault();

            // Remove login/session information only.
            sessionStorage.removeItem("currentUser");
            localStorage.removeItem("currentUser");

            window.location.href = "index.html";
        });
    });


    /* -------------------------------------------------
       11. INITIALIZE ADMIN DASHBOARD
    ------------------------------------------------- */

    displayMachines();
    displayAssignments();
    updateMachineDropdown();
    updateStatistics();

});


/* =====================================================
   MAINTAINIQ - MACHINE HISTORY
   Uses existing Local Storage records
===================================================== */

document.addEventListener("DOMContentLoaded", function () {

    const historyTable = document.getElementById("historyTable");
    const historySearch = document.getElementById("historySearch");
    const historyType = document.getElementById("historyType");
    const historyStatus = document.getElementById("historyStatus");
    const recordCount = document.getElementById("recordCount");

    function readStorage(key) {
        try {
            const data = JSON.parse(localStorage.getItem(key));
            return Array.isArray(data) ? data : [];
        } catch (error) {
            console.error("Could not read " + key, error);
            return [];
        }
    }

    function getMachines() {
        return readStorage("machines").map(machine => ({
            machineId: machine.machineId || machine.id || "",
            machineName: machine.machineName || machine.name || "Unnamed Machine",
            machineStatus: machine.machineStatus || machine.status || "Running",
            installationDate: machine.installationDate || "",
            createdAt: machine.createdAt || ""
        }));
    }

    function getAssignments() {
        const assignments = readStorage("assignments");

        if (assignments.length > 0) {
            return assignments;
        }

        return readStorage("workAssignments");
    }

    function formatDate(dateValue) {
        if (!dateValue) return "Not recorded";

        const date = new Date(dateValue);

        if (Number.isNaN(date.getTime())) {
            return "Not recorded";
        }

        return date.toLocaleDateString("en-IN", {
            day: "2-digit",
            month: "short",
            year: "numeric"
        });
    }

    function normalizeStatus(status) {
        return String(status || "Pending").trim().toLowerCase();
    }

    function getStatusClass(status) {
        const value = normalizeStatus(status);

        if (value === "running" || value === "completed") {
            return value;
        }

        if (value === "maintenance" || value === "pending") {
            return value;
        }

        if (value === "breakdown" || value === "inactive" ||
            value === "out of order") {
            return "breakdown";
        }

        if (value === "in progress" || value === "in-progress") {
            return "in-progress";
        }

        return "pending";
    }


    /* BUILD HISTORY RECORDS */

    function getHistoryRecords() {
        const machines = getMachines();
        const assignments = getAssignments();

        const records = [];

        // Machine registration records
        machines.forEach(machine => {
            records.push({
                type: "machine",
                date: machine.createdAt || machine.installationDate || "",
                machineId: machine.machineId,
                machineName: machine.machineName,
                details: "Machine registered",
                priority: "-",
                status: machine.machineStatus
            });
        });

        // Work assignment records
        assignments.forEach(task => {
            records.push({
                type: "work",
                date: task.createdAt || "",
                machineId: task.machineId || "",
                machineName:
                    task.machineName ||
                    task.machineId ||
                    task.machine ||
                    "Machine not specified",
                details:
                    task.technicianEmail ||
                    task.technician ||
                    "Technician not specified",
                description:
                    task.workDescription ||
                    task.description ||
                    "",
                priority: task.priority || "Medium",
                status: task.status || "Pending"
            });
        });

        // Newest dated records first.
        records.sort((a, b) => {
            const dateA = a.date ? new Date(a.date).getTime() : 0;
            const dateB = b.date ? new Date(b.date).getTime() : 0;

            return dateB - dateA;
        });

        return records;
    }


    /* UPDATE SUMMARY CARDS */

    function updateHistoryStatistics() {
        const machines = getMachines();
        const assignments = getAssignments();

        const totalMachines =
            document.getElementById("historyTotalMachines");

        const totalWork =
            document.getElementById("historyTotalWork");

        const pendingWork =
            document.getElementById("historyPending");

        const completedWork =
            document.getElementById("historyCompleted");

        if (totalMachines) {
            totalMachines.textContent = machines.length;
        }

        if (totalWork) {
            totalWork.textContent = assignments.length;
        }

        if (pendingWork) {
            const pending = assignments.filter(task => {
                const status = normalizeStatus(task.status);
                return status !== "completed";
            }).length;

            pendingWork.textContent = pending;
        }

        if (completedWork) {
            const completed = assignments.filter(task => {
                return normalizeStatus(task.status) === "completed";
            }).length;

            completedWork.textContent = completed;
        }
    }


    /* DISPLAY HISTORY TABLE */

    function displayHistory() {
        const records = getHistoryRecords();

        const searchValue = historySearch.value.trim().toLowerCase();
        const selectedType = historyType.value;
        const selectedStatus = historyStatus.value;

        const filteredRecords = records.filter(record => {

            const searchableText = [
                record.machineId,
                record.machineName,
                record.details,
                record.description,
                record.priority,
                record.status
            ].join(" ").toLowerCase();

            const matchesSearch =
                searchableText.includes(searchValue);

            const matchesType =
                selectedType === "all" ||
                record.type === selectedType;

            const matchesStatus =
                selectedStatus === "all" ||
                normalizeStatus(record.status) === selectedStatus;

            return matchesSearch && matchesType && matchesStatus;
        });

        historyTable.innerHTML = "";

        recordCount.textContent =
            filteredRecords.length +
            (filteredRecords.length === 1 ? " Record" : " Records");

        if (filteredRecords.length === 0) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 6;
            cell.className = "empty-message";
            cell.textContent =
                "No history records found. Add a machine or assign work to see records here.";

            row.appendChild(cell);
            historyTable.appendChild(row);
            return;
        }

        filteredRecords.forEach(record => {

            const row = document.createElement("tr");

            // DATE
            const dateCell = document.createElement("td");
            dateCell.textContent = formatDate(record.date);

            // RECORD TYPE
            const typeCell = document.createElement("td");
            const typeBadge = document.createElement("span");

            typeBadge.className =
                record.type === "work"
                    ? "record-type work"
                    : "record-type";

            typeBadge.textContent =
                record.type === "work"
                    ? "Work Assignment"
                    : "Machine Registration";

            typeCell.appendChild(typeBadge);

            // MACHINE DETAILS
            const machineCell = document.createElement("td");

            const machineName = document.createElement("strong");
            machineName.className = "machine-name";
            machineName.textContent = record.machineName;

            const machineId = document.createElement("small");
            machineId.className = "machine-id";
            machineId.textContent = record.machineId
                ? "ID: " + record.machineId
                : "ID not available";

            machineCell.appendChild(machineName);
            machineCell.appendChild(machineId);

            // TECHNICIAN / DETAILS
            const detailsCell = document.createElement("td");

            if (record.type === "work") {
                const technician = document.createElement("strong");
                technician.textContent = record.details;

                const description = document.createElement("small");
                description.className = "machine-id";
                description.textContent =
                    record.description || "No work description";

                detailsCell.appendChild(technician);
                detailsCell.appendChild(description);
            } else {
                detailsCell.textContent = record.details;
            }

            // PRIORITY
            const priorityCell = document.createElement("td");
            priorityCell.textContent = record.priority;

            // STATUS
            const statusCell = document.createElement("td");
            const statusBadge = document.createElement("span");

            statusBadge.className =
                "status " + getStatusClass(record.status);

            statusBadge.textContent = record.status;

            statusCell.appendChild(statusBadge);

            row.appendChild(dateCell);
            row.appendChild(typeCell);
            row.appendChild(machineCell);
            row.appendChild(detailsCell);
            row.appendChild(priorityCell);
            row.appendChild(statusCell);

            historyTable.appendChild(row);
        });
    }


    /* SEARCH AND FILTER */

    historySearch.addEventListener("input", displayHistory);
    historyType.addEventListener("change", displayHistory);
    historyStatus.addEventListener("change", displayHistory);

    document.getElementById("resetFilters").addEventListener("click", function () {
        historySearch.value = "";
        historyType.value = "all";
        historyStatus.value = "all";

        displayHistory();
    });


    /* INITIAL LOAD */

    updateHistoryStatistics();
    displayHistory();


    /* REFRESH WHEN LOCAL STORAGE CHANGES IN ANOTHER TAB */

    window.addEventListener("storage", function (event) {
        if (
            event.key === "machines" ||
            event.key === "assignments" ||
            event.key === "workAssignments"
        ) {
            updateHistoryStatistics();
            displayHistory();
        }
    });

});

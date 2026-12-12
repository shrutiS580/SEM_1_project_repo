
document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // 1. ELEMENTS
    // =====================================

    const repairForm = document.getElementById("repairForm");
    const repairTable = document.getElementById("repairTable");
    const machineSelect = document.getElementById("repairMachine");
    const partsCost = document.getElementById("partsCost");
    const labourCost = document.getElementById("labourCost");
    const totalCost = document.getElementById("totalCost");
    const repairMessage = document.getElementById("repairMessage");
    const repairSearch = document.getElementById("repairSearch");


    // =====================================
    // 2. LOCAL STORAGE
    // =====================================

    function readStorage(key) {

        try {
            const data = JSON.parse(localStorage.getItem(key) || "[]");
            return Array.isArray(data) ? data : [];
        } catch (error) {
            console.error("Unable to read " + key, error);
            return [];
        }

    }


    function saveRepairs() {
        localStorage.setItem(
            "repairRecords",
            JSON.stringify(repairs)
        );
    }


    let repairs = readStorage("repairRecords");
    let machines = readStorage("machines");


    // =====================================
    // 3. MACHINE DROPDOWN
    // =====================================

    function loadMachineOptions() {

        machineSelect.innerHTML =
            '<option value="">Choose a machine</option>';

        machines.forEach(function (machine) {

            const id = machine.machineId || machine.id;
            const name = machine.machineName || machine.name;

            if (!id) return;

            const option = document.createElement("option");

            option.value = id;
            option.textContent = id + " - " + (name || "Unnamed Machine");

            machineSelect.appendChild(option);

        });

        if (machines.length === 0) {

            const option = document.createElement("option");

            option.value = "";
            option.textContent = "Please register a machine first";
            option.disabled = true;

            machineSelect.appendChild(option);

        }

    }


    // =====================================
    // 4. AUTOMATIC COST CALCULATION
    // =====================================

    function calculateTotal() {

        const parts = Number(partsCost.value) || 0;
        const labour = Number(labourCost.value) || 0;

        const total = parts + labour;

        totalCost.value = formatCurrency(total);

        return total;

    }


    partsCost.addEventListener("input", calculateTotal);
    labourCost.addEventListener("input", calculateTotal);


    function formatCurrency(amount) {

        return "₹" + Number(amount || 0).toLocaleString("en-IN", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });

    }


    // =====================================
    // 5. MESSAGE
    // =====================================

    function showMessage(message, type) {

        repairMessage.textContent = message;
        repairMessage.className = "repair-message " + type;

        setTimeout(function () {
            repairMessage.style.display = "none";
        }, 4000);

        repairMessage.style.display = "block";

    }


    // =====================================
    // 6. SAVE REPAIR RECORD
    // =====================================

    repairForm.addEventListener("submit", function (event) {

        event.preventDefault();

        const machineId = machineSelect.value;
        const technician = document.getElementById("repairTechnician").value;
        const date = document.getElementById("repairDate").value;
        const type = document.getElementById("repairType").value;
        const description = document.getElementById("repairDescription").value.trim();
        const parts = Number(partsCost.value);
        const labour = Number(labourCost.value);
        const status = document.getElementById("repairStatus").value;


        if (!machineId || !technician || !date || !type || !description) {
            showMessage("Please fill in all repair details.", "error");
            return;
        }

        if (
            partsCost.value === "" ||
            labourCost.value === "" ||
            !Number.isFinite(parts) ||
            !Number.isFinite(labour) ||
            parts < 0 ||
            labour < 0
        ) {
            showMessage("Please enter valid non-negative repair costs.", "error");
            return;
        }

        const selectedMachine = machines.find(function (machine) {
            return String(machine.machineId || machine.id) === machineId;
        });

        if (!selectedMachine) {
            showMessage("Selected machine was not found. Refresh the page.", "error");
            return;
        }

        const machineName =
            selectedMachine.machineName ||
            selectedMachine.name ||
            "Unnamed Machine";


        const newRepair = {

            repairId: "REP-" + Date.now(),

            machineId: machineId,

            machineName: machineName,

            technician: technician,

            repairDate: date,

            repairType: type,

            description: description,

            partsCost: parts,

            labourCost: labour,

            totalCost: parts + labour,

            repairStatus: status,

            createdAt: new Date().toISOString()

        };


        repairs.push(newRepair);

        saveRepairs();

        displayRepairs();

        updateStatistics();

        repairForm.reset();

        totalCost.value = "₹0.00";

        showMessage("Repair record saved successfully!", "success");

    });


    // =====================================
    // 7. DISPLAY REPAIR RECORDS
    // =====================================

    function displayRepairs(data = repairs) {

        repairTable.innerHTML = "";

        if (data.length === 0) {

            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 9;
            cell.textContent = "No repair records available.";
            cell.style.textAlign = "center";
            cell.style.padding = "25px";

            row.appendChild(cell);
            repairTable.appendChild(row);

            document.getElementById("recordCount").textContent =
                "0 repair records";

            return;

        }


        data.forEach(function (repair) {

            const row = document.createElement("tr");


            function addCell(value) {

                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);

                return cell;

            }


            addCell(repair.repairDate || "Not recorded");

            addCell(
                (repair.machineId || "") +
                " - " +
                (repair.machineName || "Unnamed Machine")
            );

            addCell(repair.technician || "Not assigned");

            addCell(repair.repairType || "Other");

            addCell(formatCurrency(repair.partsCost));

            addCell(formatCurrency(repair.labourCost));

            addCell(formatCurrency(repair.totalCost));


            // Status
            const statusCell = document.createElement("td");

            const badge = document.createElement("span");

            badge.className =
                "status-badge status-" +
                String(repair.repairStatus || "Pending")
                    .toLowerCase()
                    .replace(/\s+/g, "-");

            badge.textContent = repair.repairStatus || "Pending";

            statusCell.appendChild(badge);
            row.appendChild(statusCell);


            // Delete button
            const actionCell = document.createElement("td");

            const deleteButton = document.createElement("button");

            deleteButton.type = "button";
            deleteButton.className = "delete-btn";
            deleteButton.innerHTML = '<i class="fa-solid fa-trash"></i>';
            deleteButton.title = "Delete repair record";


            deleteButton.addEventListener("click", function () {

                const confirmed = confirm(
                    "Are you sure you want to delete this repair record?"
                );

                if (!confirmed) return;

                repairs = repairs.filter(function (item) {
                    return item.repairId !== repair.repairId;
                });

                saveRepairs();

                displayRepairs();

                updateStatistics();

            });


            actionCell.appendChild(deleteButton);
            row.appendChild(actionCell);

            repairTable.appendChild(row);

        });


        document.getElementById("recordCount").textContent =
            data.length + (data.length === 1
                ? " repair record"
                : " repair records");

    }


    // =====================================
    // 8. DASHBOARD STATISTICS
    // =====================================

    function updateStatistics() {

        const totalCostValue = repairs.reduce(function (sum, repair) {

            return sum + (Number(repair.totalCost) || 0);

        }, 0);


        const pending = repairs.filter(function (repair) {
            return repair.repairStatus === "Pending" ||
                   repair.repairStatus === "In Progress";
        }).length;


        const completed = repairs.filter(function (repair) {
            return repair.repairStatus === "Completed";
        }).length;


        document.getElementById("totalRepairCost").textContent =
            formatCurrency(totalCostValue);

        document.getElementById("totalRepairs").textContent =
            repairs.length;

        document.getElementById("pendingRepairs").textContent =
            pending;

        document.getElementById("completedRepairs").textContent =
            completed;

    }


    // =====================================
    // 9. SEARCH REPAIR RECORDS
    // =====================================

    repairSearch.addEventListener("input", function () {

        const searchValue = repairSearch.value.toLowerCase().trim();

        const filtered = repairs.filter(function (repair) {

            return (
                String(repair.machineId || "").toLowerCase().includes(searchValue) ||
                String(repair.machineName || "").toLowerCase().includes(searchValue) ||
                String(repair.technician || "").toLowerCase().includes(searchValue) ||
                String(repair.repairType || "").toLowerCase().includes(searchValue) ||
                String(repair.repairStatus || "").toLowerCase().includes(searchValue) ||
                String(repair.description || "").toLowerCase().includes(searchValue)
            );

        });

        displayRepairs(filtered);

    });


    // =====================================
    // 10. LOGOUT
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
    // 11. INITIALIZE PAGE
    // =====================================

    loadMachineOptions();

    displayRepairs();

    updateStatistics();

    console.log("MaintainIQ Costs & Repairs page loaded.");

});

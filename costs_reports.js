
const repairForm = document.getElementById("repairForm");
const repairTable = document.getElementById("repairTable");

const partsCost = document.getElementById("partsCost");
const labourCost = document.getElementById("labourCost");
const otherCost = document.getElementById("otherCost");
const calculatedCost = document.getElementById("calculatedCost");

// Calculate total repair cost automatically
function calculateTotal() {
    const parts = Number(partsCost.value) || 0;
    const labour = Number(labourCost.value) || 0;
    const other = Number(otherCost.value) || 0;

    calculatedCost.value =
        "₹" + (parts + labour + other).toFixed(2);
}

[partsCost, labourCost, otherCost].forEach(input => {
    input.addEventListener("input", calculateTotal);
});

// Prevent HTML injection
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

// Save repair record
repairForm.addEventListener("submit", function(event) {
    event.preventDefault();

    const id = document.getElementById("repairId").value.trim();
    const machine = document.getElementById("machineName").value.trim();
    const workOrder = document.getElementById("workOrderId").value.trim();
    const technician = document.getElementById("technician").value.trim();
    const date = document.getElementById("repairDate").value;
    const status = document.getElementById("repairStatus").value;

    const parts = Number(partsCost.value);
    const labour = Number(labourCost.value);
    const other = Number(otherCost.value) || 0;

    if (parts < 0 || labour < 0 || other < 0) {
        alert("Costs cannot be negative.");
        return;
    }

    const existingRows = [...repairTable.querySelectorAll("tr")];

    const duplicate = existingRows.some(row =>
        row.cells[0].textContent.trim().toLowerCase() === id.toLowerCase()
    );

    if (duplicate) {
        alert("Repair ID already exists!");
        return;
    }

    const total = parts + labour + other;

    const statusClass = status === "In Progress"
        ? "progress"
        : status.toLowerCase();

    const description = document.getElementById("description").value.trim();

    const row = document.createElement("tr");

    row.innerHTML = `
        <td>${escapeHTML(id)}</td>
        <td>${escapeHTML(machine)}</td>
        <td>${escapeHTML(workOrder)}</td>
        <td>${escapeHTML(technician)}</td>
        <td>${escapeHTML(date)}</td>
        <td>${formatMoney(parts)}</td>
        <td>${formatMoney(labour)}</td>
        <td>${formatMoney(total)}</td>
        <td><span class="status ${statusClass}">${status}</span></td>
        <td><button class="view-btn" onclick="viewRepair(this)">View</button></td>
    `;

    // Keep description with the row for viewing
    row.dataset.otherCost = String(other);
    row.dataset.description = description;

    repairTable.appendChild(row);

    repairForm.reset();
    calculatedCost.value = "₹0.00";

    updateStatistics();
    applyFilters();

    alert("Repair record saved successfully!");
});

// Format Indian Rupees
function formatMoney(amount) {
    return "₹" + Number(amount).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

// View repair details
function viewRepair(button) {
    const row = button.closest("tr");
    const cells = row.cells;

    alert(
        "REPAIR DETAILS\n\n" +
        "Repair ID: " + cells[0].textContent + "\n" +
        "Machine: " + cells[1].textContent + "\n" +
        "Work Order: " + cells[2].textContent + "\n" +
        "Technician: " + cells[3].textContent + "\n" +
        "Repair Date: " + cells[4].textContent + "\n" +
        "Parts Cost: " + cells[5].textContent + "\n" +
        "Labour Cost: " + cells[6].textContent + "\n" +
        "Other Expenses: " + formatMoney(row.dataset.otherCost || 0) + "\n" +
        "Total Cost: " + cells[7].textContent + "\n" +
        "Status: " + cells[8].textContent + "\n" +
        "Description: " + (row.dataset.description || "Not provided")
    );
}

// Update statistics
function updateStatistics() {
    const rows = [...repairTable.querySelectorAll("tr")];

    let total = 0;
    let completed = 0;

    rows.forEach(row => {
        total += Number(
            row.cells[7].textContent.replace(/[₹,]/g, "")
        ) || 0;

        if (row.cells[8].textContent.trim() === "Completed") {
            completed++;
        }
    });

    const average = rows.length ? total / rows.length : 0;

    document.getElementById("totalCost").textContent = formatMoney(total);
    document.getElementById("totalRepairs").textContent = rows.length;
    document.getElementById("averageCost").textContent = formatMoney(average);
    document.getElementById("completedRepairs").textContent = completed;
}

// Search and filter
function applyFilters() {
    const search = document.getElementById("searchInput").value.toLowerCase();
    const status = document.getElementById("statusFilter").value;

    let visibleCount = 0;

    [...repairTable.querySelectorAll("tr")].forEach(row => {
        const matchesSearch = row.textContent.toLowerCase().includes(search);
        const rowStatus = row.cells[8].textContent.trim();
        const matchesStatus = !status || rowStatus === status;

        const show = matchesSearch && matchesStatus;

        row.style.display = show ? "" : "none";

        if (show) visibleCount++;
    });

    document.getElementById("noRecords").style.display =
        visibleCount === 0 ? "block" : "none";
}

document.getElementById("searchInput").addEventListener("input", applyFilters);
document.getElementById("statusFilter").addEventListener("change", applyFilters);

document.getElementById("resetBtn").addEventListener("click", function() {
    document.getElementById("searchInput").value = "";
    document.getElementById("statusFilter").value = "";
    applyFilters();
});

// Export repair records to CSV
function exportCSV() {
    const rows = [...repairTable.querySelectorAll("tr")];

    const headers = [
        "Repair ID", "Machine", "Work Order", "Technician",
        "Date", "Parts Cost", "Labour Cost", "Total Cost", "Status"
    ];

    const csvRows = [
        headers,
        ...rows.map(row => [
            ...Array.from(row.cells).slice(0, 9).map(cell =>
                cell.textContent.trim()
            )
        ])
    ];

    const csv = csvRows.map(row =>
        row.map(value =>
            '"' + String(value).replace(/"/g, '""') + '"'
        ).join(",")
    ).join("\n");

    const blob = new Blob(["\uFEFF" + csv], {
        type: "text/csv;charset=utf-8;"
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "MaintainIQ_Repair_Reports.csv";
    link.click();

    URL.revokeObjectURL(url);
}

// Initial load
updateStatistics();
applyFilters();

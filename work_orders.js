
const table = document.getElementById("ordersTable");
const form = document.getElementById("orderForm");
const modal = document.getElementById("orderModal");

let editingRow = null;

// Open create form
function openAddModal() {
    editingRow = null;
    form.reset();

    document.getElementById("modalTitle").textContent = "Create Work Order";
    document.getElementById("orderId").disabled = false;

    modal.style.display = "flex";
}

// Close modal
function closeModal() {
    modal.style.display = "none";
    form.reset();
    editingRow = null;
}

// Create or update work order
form.addEventListener("submit", function(event) {
    event.preventDefault();

    const orderId = document.getElementById("orderId").value.trim();
    const machine = document.getElementById("machine").value.trim();
    const issue = document.getElementById("issue").value.trim();
    const technician = document.getElementById("technician").value.trim() || "Not Assigned";
    const priority = document.getElementById("priority").value;
    const date = document.getElementById("requestDate").value;
    const status = document.getElementById("orderStatus").value;

    if (!orderId || !machine || !issue || !date) {
        alert("Please fill all required fields.");
        return;
    }

    // Check duplicate ID
    const rows = [...table.querySelectorAll("tr")];

    const duplicate = rows.some(row =>
        row !== editingRow &&
        row.cells[0].textContent.trim().toLowerCase() === orderId.toLowerCase()
    );

    if (duplicate) {
        alert("This Work Order ID already exists!");
        return;
    }

    const priorityClass = priority.toLowerCase();
    const statusClass = status === "In Progress"
        ? "progress"
        : status.toLowerCase();

    const rowHTML = `
        <td>${escapeHTML(orderId)}</td>
        <td>${escapeHTML(machine)}</td>
        <td>${escapeHTML(issue)}</td>
        <td>${escapeHTML(technician)}</td>
        <td><span class="priority ${priorityClass}">${priority}</span></td>
        <td>${escapeHTML(date)}</td>
        <td><span class="status ${statusClass}">${status}</span></td>
        <td>
            <button class="view-btn" onclick="viewOrder(this)">View</button>
            <button class="edit-btn" onclick="editOrder(this)">Edit</button>
        </td>
    `;

    if (editingRow) {
        editingRow.innerHTML = rowHTML;
    } else {
        const newRow = document.createElement("tr");
        newRow.innerHTML = rowHTML;
        table.appendChild(newRow);
    }

    closeModal();
    updateStatistics();
    applyFilters();

    alert(editingRow ? "Work order updated!" : "Work order created!");
});

// Prevent HTML injection from user-entered values
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

// View work order
function viewOrder(button) {
    const row = button.closest("tr");
    const cells = row.cells;

    alert(
        "WORK ORDER DETAILS\n\n" +
        "ID: " + cells[0].textContent + "\n" +
        "Machine: " + cells[1].textContent + "\n" +
        "Issue: " + cells[2].textContent + "\n" +
        "Technician: " + cells[3].textContent + "\n" +
        "Priority: " + cells[4].textContent + "\n" +
        "Date: " + cells[5].textContent + "\n" +
        "Status: " + cells[6].textContent
    );
}

// Edit work order
function editOrder(button) {
    editingRow = button.closest("tr");

    const cells = editingRow.cells;

    document.getElementById("modalTitle").textContent = "Edit Work Order";

    document.getElementById("orderId").value = cells[0].textContent;
    document.getElementById("orderId").disabled = true;
    document.getElementById("machine").value = cells[1].textContent;
    document.getElementById("issue").value = cells[2].textContent;
    document.getElementById("technician").value =
        cells[3].textContent === "Not Assigned" ? "" : cells[3].textContent;
    document.getElementById("priority").value = cells[4].textContent.trim();
    document.getElementById("requestDate").value = cells[5].textContent;
    document.getElementById("orderStatus").value = cells[6].textContent.trim();

    modal.style.display = "flex";
}

// Statistics
function updateStatistics() {
    const rows = [...table.querySelectorAll("tr")];

    let pending = 0;
    let progress = 0;
    let completed = 0;

    rows.forEach(row => {
        const status = row.cells[6].textContent.trim();

        if (status === "Pending") pending++;
        if (status === "In Progress") progress++;
        if (status === "Completed") completed++;
    });

    document.getElementById("totalOrders").textContent = rows.length;
    document.getElementById("pendingOrders").textContent = pending;
    document.getElementById("progressOrders").textContent = progress;
    document.getElementById("completedOrders").textContent = completed;
}

// Search and filters
function applyFilters() {
    const search = document.getElementById("searchInput").value.toLowerCase();
    const status = document.getElementById("statusFilter").value;
    const priority = document.getElementById("priorityFilter").value;

    let visibleCount = 0;

    [...table.querySelectorAll("tr")].forEach(row => {
        const rowText = row.textContent.toLowerCase();
        const rowStatus = row.cells[6].textContent.trim();
        const rowPriority = row.cells[4].textContent.trim();

        const matchesSearch = rowText.includes(search);
        const matchesStatus = !status || rowStatus === status;
        const matchesPriority = !priority || rowPriority === priority;

        const show = matchesSearch && matchesStatus && matchesPriority;

        row.style.display = show ? "" : "none";

        if (show) visibleCount++;
    });

    document.getElementById("noRecords").style.display =
        visibleCount === 0 ? "block" : "none";
}

document.getElementById("searchInput").addEventListener("input", applyFilters);
document.getElementById("statusFilter").addEventListener("change", applyFilters);
document.getElementById("priorityFilter").addEventListener("change", applyFilters);

document.getElementById("resetBtn").addEventListener("click", function() {
    document.getElementById("searchInput").value = "";
    document.getElementById("statusFilter").value = "";
    document.getElementById("priorityFilter").value = "";

    applyFilters();
});

// Initial statistics
updateStatistics();
applyFilters();

// Close modal when clicking outside
modal.addEventListener("click", function(event) {
    if (event.target === modal) {
        closeModal();
    }
});

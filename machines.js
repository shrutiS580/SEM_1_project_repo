
const machineTable = document.getElementById("machineTable");
const searchInput = document.getElementById("searchInput");
const statusFilter = document.getElementById("statusFilter");
const resetBtn = document.getElementById("resetBtn");

const modal = document.getElementById("machineModal");
const modalTitle = document.getElementById("modalTitle");
const modalDetails = document.getElementById("modalDetails");
const closeModal = document.getElementById("closeModal");
const noRecords = document.getElementById("noRecords");

// UPDATE MACHINE STATISTICS

function updateStatistics() {

    const rows = [...machineTable.querySelectorAll("tr")];

    let operational = 0;
    let maintenance = 0;
    let inactive = 0;

    rows.forEach(row => {

        const status = row.cells[5]?.innerText.trim();

        if (status === "Operational") operational++;
        if (status === "Under Maintenance") maintenance++;
        if (status === "Inactive") inactive++;

    });

    document.getElementById("totalMachines").textContent = rows.length;
    document.getElementById("operationalMachines").textContent = operational;
    document.getElementById("maintenanceMachines").textContent = maintenance;
    document.getElementById("inactiveMachines").textContent = inactive;
}

// SEARCH AND FILTER

function filterMachines() {

    const search = searchInput.value.toLowerCase();
    const selectedStatus = statusFilter.value;

    const rows = machineTable.querySelectorAll("tr");

    let visible = 0;

    rows.forEach(row => {

        const text = row.innerText.toLowerCase();
        const status = row.cells[5]?.innerText.trim();

        const matchesSearch = text.includes(search);

        const matchesStatus =
            selectedStatus === "all" ||
            status === selectedStatus;

        if (matchesSearch && matchesStatus) {
            row.style.display = "";
            visible++;
        } else {
            row.style.display = "none";
        }

    });

    noRecords.style.display = visible === 0 ? "block" : "none";
}

searchInput.addEventListener("input", filterMachines);
statusFilter.addEventListener("change", filterMachines);

// RESET

resetBtn.addEventListener("click", function() {

    searchInput.value = "";
    statusFilter.value = "all";

    filterMachines();

});

// GET MACHINE ROW

function getMachineRow(id) {

    return [...machineTable.querySelectorAll("tr")]
        .find(row => row.cells[0].textContent.trim() === id);

}

// VIEW MACHINE

machineTable.addEventListener("click", function(event) {

    const viewButton = event.target.closest(".view-btn");

    if (!viewButton) return;

    const row = getMachineRow(viewButton.dataset.id);

    if (!row) return;

    const cells = row.cells;

    modalTitle.textContent = "Machine Details";

    modalDetails.replaceChildren();

    const details = [
        ["Machine ID", cells[0].textContent],
        ["Machine Name", cells[1].textContent],
        ["Category", cells[2].textContent],
        ["Location", cells[3].textContent],
        ["Installation Date", cells[4].textContent],
        ["Status", cells[5].textContent]
    ];

    details.forEach(([label, value]) => {

        const p = document.createElement("p");
        const strong = document.createElement("strong");

        strong.textContent = label + ": ";

        p.append(strong, document.createTextNode(value));
        modalDetails.appendChild(p);

    });

    modal.style.display = "flex";

});

// EDIT MACHINE

machineTable.addEventListener("click", function(event) {

    const editButton = event.target.closest(".edit-btn");

    if (!editButton) return;

    const row = getMachineRow(editButton.dataset.id);

    if (!row) return;

    const cells = row.cells;

    modalTitle.textContent = "Edit Machine";

    modalDetails.innerHTML = `
        <form id="editMachineForm">

            <label>Machine Name</label>
            <input type="text" id="editName" required>

            <label>Category</label>
            <input type="text" id="editCategory" required>

            <label>Location</label>
            <input type="text" id="editLocation" required>

            <label>Installation Date</label>
            <input type="date" id="editDate" required>

            <label>Machine Status</label>
            <select id="editStatus">
                <option>Operational</option>
                <option>Under Maintenance</option>
                <option>Inactive</option>
            </select>

            <button type="submit" class="save-btn">
                Save Changes
            </button>

        </form>
    `;

    document.getElementById("editName").value = cells[1].textContent;
    document.getElementById("editCategory").value = cells[2].textContent;
    document.getElementById("editLocation").value = cells[3].textContent;
    document.getElementById("editDate").value = cells[4].textContent;
    document.getElementById("editStatus").value = cells[5].textContent.trim();

    document.getElementById("editMachineForm")
        .addEventListener("submit", function(e) {

            e.preventDefault();

            cells[1].textContent = document.getElementById("editName").value.trim();
            cells[2].textContent = document.getElementById("editCategory").value.trim();
            cells[3].textContent = document.getElementById("editLocation").value.trim();
            cells[4].textContent = document.getElementById("editDate").value;

            const status = document.getElementById("editStatus").value;

            const statusClass = {
                "Operational": "operational",
                "Under Maintenance": "maintenance",
                "Inactive": "inactive"
            };

            cells[5].innerHTML =
                `<span class="${statusClass[status]}">${status}</span>`;

            modal.style.display = "none";

            updateStatistics();
            filterMachines();

            alert("Machine updated successfully!");

        });

    modal.style.display = "flex";

});

// DELETE MACHINE

machineTable.addEventListener("click", function(event) {

    const deleteButton = event.target.closest(".delete-btn");

    if (!deleteButton) return;

    const id = deleteButton.dataset.id;
    const row = getMachineRow(id);

    if (!row) return;

    const confirmDelete = confirm(
        "Are you sure you want to delete machine " + id + "?"
    );

    if (confirmDelete) {

        row.remove();

        updateStatistics();
        filterMachines();

        alert("Machine deleted successfully!");

    }

});

// CLOSE MODAL

closeModal.addEventListener("click", function() {
    modal.style.display = "none";
});

modal.addEventListener("click", function(event) {

    if (event.target === modal) {
        modal.style.display = "none";
    }

});

document.addEventListener("keydown", function(event) {

    if (event.key === "Escape") {
        modal.style.display = "none";
    }

});

// INITIALIZE

updateStatistics();
filterMachines();

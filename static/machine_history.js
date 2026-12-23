
const searchInput = document.getElementById("searchInput");
const statusFilter = document.getElementById("statusFilter");
const resetBtn = document.getElementById("resetBtn");
const historyTable = document.getElementById("historyTable");
const noRecords = document.getElementById("noRecords");

const modal = document.getElementById("historyModal");
const modalDetails = document.getElementById("modalDetails");
const closeModal = document.getElementById("closeModal");

// SEARCH AND FILTER

function filterRecords() {

    const searchValue = searchInput.value.toLowerCase();
    const selectedStatus = statusFilter.value;

    const rows = historyTable.querySelectorAll("tr");

    let visibleCount = 0;

    rows.forEach(row => {

        const rowText = row.innerText.toLowerCase();
        const status = row.querySelector("td:nth-child(8)")
            .innerText.trim();

        const matchesSearch = rowText.includes(searchValue);

        const matchesStatus =
            selectedStatus === "all" ||
            status === selectedStatus;

        if (matchesSearch && matchesStatus) {
            row.style.display = "";
            visibleCount++;
        } else {
            row.style.display = "none";
        }

    });

    noRecords.style.display =
        visibleCount === 0 ? "block" : "none";
}

searchInput.addEventListener("input", filterRecords);
statusFilter.addEventListener("change", filterRecords);

// RESET FILTERS

resetBtn.addEventListener("click", function() {

    searchInput.value = "";
    statusFilter.value = "all";

    filterRecords();

});

// VIEW MAINTENANCE DETAILS

historyTable.addEventListener("click", function(event) {

    const button = event.target.closest(".view-btn");

    if (!button) return;

    const row = button.closest("tr");

    const cells = row.querySelectorAll("td");

    modalDetails.innerHTML = `
        <p><strong>Record ID:</strong> ${cells[0].textContent}</p>
        <p><strong>Machine ID:</strong> ${cells[1].textContent}</p>
        <p><strong>Machine Name:</strong> ${cells[2].textContent}</p>
        <p><strong>Maintenance Date:</strong> ${cells[3].textContent}</p>
        <p><strong>Issue / Repair:</strong> ${cells[4].textContent}</p>
        <p><strong>Technician:</strong> ${cells[5].textContent}</p>
        <p><strong>Repair Cost:</strong> ${cells[6].textContent}</p>
        <p><strong>Status:</strong> ${cells[7].textContent}</p>
    `;

    modal.style.display = "flex";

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

// ESCAPE KEY

document.addEventListener("keydown", function(event) {

    if (event.key === "Escape") {
        modal.style.display = "none";
    }

});

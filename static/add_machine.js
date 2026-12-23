
const machineForm = document.getElementById("machineForm");

machineForm.addEventListener("submit", function(event) {
    event.preventDefault();

    const machine = {
        machineId: document.getElementById("machineId").value.trim(),
        machineName: document.getElementById("machineName").value.trim(),
        category: document.getElementById("category").value,
        location: document.getElementById("location").value,
        purchaseDate: document.getElementById("purchaseDate").value,
        status: document.getElementById("status").value,
        description: document.getElementById("description").value.trim()
    };

    // Check for duplicate machine ID in browser storage
    const machines = JSON.parse(localStorage.getItem("machines")) || [];

    const duplicate = machines.some(
        item => item.machineId.toLowerCase() === machine.machineId.toLowerCase()
    );

    if (duplicate) {
        alert("This Machine ID already exists!");
        return;
    }

    machines.push(machine);

    localStorage.setItem("machines", JSON.stringify(machines));

    alert("Machine added successfully!");

    machineForm.reset();
});

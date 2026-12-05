
function updateTask(button) {
    const row = button.closest("tr");
    const status = row.querySelector(".task-status").value;

    alert("Work order status updated to: " + status);

    if (status === "Completed") {
        row.style.backgroundColor = "#e3f8e8";
    }
}

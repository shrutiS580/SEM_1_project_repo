
document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("machineForm");
    const message = document.getElementById("formMessage");

    const fields = [
        "machineId",
        "machineName",
        "machineType",
        "department",
        "installationDate",
        "machineStatus"
    ];

    if (!form || !message) {
        alert("Machine form or message section not found. Check HTML.");
        return;
    }

    // Today's date in local format
    function getToday() {
        const now = new Date();

        const year = now.getFullYear();
        const month = String(now.getMonth() + 1).padStart(2, "0");
        const day = String(now.getDate()).padStart(2, "0");

        return `${year}-${month}-${day}`;
    }

    const dateField = document.getElementById("installationDate");
    dateField.max = getToday();

    // Display messages
    function showMessage(text, type) {
        message.textContent = text;
        message.className = "form-message " + type;
        message.style.display = "block";
    }

    // Clear errors
    function clearErrors() {
        fields.forEach(id => {
            const input = document.getElementById(id);
            const error = document.getElementById(id + "Error");

            input.classList.remove("input-error");

            if (error) {
                error.textContent = "";
            }
        });
    }

    // Show field errors
    function showError(id, text) {
        const input = document.getElementById(id);
        const error = document.getElementById(id + "Error");

        input.classList.add("input-error");

        if (error) {
            error.textContent = text;
        }
    }

    // Get machine records safely
    function getMachines() {
        const saved = localStorage.getItem("machines");

        if (!saved) {
            return [];
        }

        const data = JSON.parse(saved);

        if (!Array.isArray(data)) {
            throw new Error("Invalid machine storage format.");
        }

        return data;
    }

    // SAVE MACHINE
    form.addEventListener("submit", function (event) {

        event.preventDefault();

        clearErrors();
        message.style.display = "none";

        const machine = {
            machineId: document.getElementById("machineId").value.trim(),
            machineName: document.getElementById("machineName").value.trim(),
            machineType: document.getElementById("machineType").value,
            department: document.getElementById("department").value,
            installationDate: dateField.value,
            machineStatus: document.getElementById("machineStatus").value
        };

        let valid = true;

        // Required field validation
        fields.forEach(id => {
            if (!machine[id]) {
                showError(id, "This field is required.");
                valid = false;
            }
        });

        // Machine ID validation
        if (machine.machineId &&
            !/^[A-Za-z0-9-]{3,20}$/.test(machine.machineId)) {

            showError("machineId",
                "Use 3-20 letters, numbers or hyphens.");

            valid = false;
        }

        // Machine name validation
        if (machine.machineName &&
            !/^[A-Za-z0-9 _-]{2,60}$/.test(machine.machineName)) {

            showError("machineName",
                "Enter a valid machine name.");

            valid = false;
        }

        // Date validation
        if (machine.installationDate) {

            const date = new Date(
                machine.installationDate + "T12:00:00"
            );

            if (
                isNaN(date.getTime()) ||
                date.toLocaleDateString("en-CA") !== machine.installationDate
            ) {
                showError("installationDate",
                    "Please enter a valid installation date.");
                valid = false;
            }
            else if (machine.installationDate > getToday()) {
                showError("installationDate",
                    "Future installation dates are not allowed.");
                valid = false;
            }
        }

        if (!valid) {
            showMessage(
                "Please correct the highlighted fields.",
                "error"
            );
            return;
        }

        try {

            // Read existing records
            const machines = getMachines();

            // SAFE duplicate checking
            const duplicate = machines.some(item => {

                if (!item || typeof item !== "object") {
                    return false;
                }

                const existingId = String(item.machineId || "");

                return existingId.toLowerCase() ===
                    machine.machineId.toLowerCase();
            });

            if (duplicate) {

                showError("machineId",
                    "This Machine ID already exists.");

                showMessage(
                    "Machine ID already exists. Use another ID.",
                    "error"
                );

                return;
            }

            // Add new machine
            machines.push(machine);

            // Save records in Local Storage
            localStorage.setItem(
                "machines",
                JSON.stringify(machines)
            );

            // Verify saved data
            const savedMachines = getMachines();

            const saved = savedMachines.some(item => {

                if (!item || typeof item !== "object") {
                    return false;
                }

                return String(item.machineId || "").toLowerCase() ===
                    machine.machineId.toLowerCase();
            });

            if (!saved) {
                throw new Error("Machine saving verification failed.");
            }

            // Success
            showMessage(
                "Machine added successfully! Machine ID: " +
                machine.machineId,
                "success"
            );

            // Reset form
            form.reset();

            dateField.max = getToday();

            console.log("Machine saved successfully:", machine);
            console.log("All machine records:", savedMachines);

        }
        catch (error) {

            console.error("Machine saving error:", error);

            showMessage(
                "Saving failed: " + error.message,
                "error"
            );
        }

    });

    // Remove errors when fields change
    fields.forEach(id => {

        const input = document.getElementById(id);

        ["input", "change"].forEach(eventName => {

            input.addEventListener(eventName, function () {

                input.classList.remove("input-error");

                const error = document.getElementById(id + "Error");

                if (error) {
                    error.textContent = "";
                }
            });
        });
    });

    // Reset form
    form.addEventListener("reset", function () {

        setTimeout(function () {
            clearErrors();
            message.style.display = "none";
        }, 0);

    });

});


document.addEventListener("DOMContentLoaded", function () {

    const roleCards = document.querySelectorAll(".role-card");
    const roleInput = document.getElementById("role");
    const buttonText = document.getElementById("buttonText");

    // ROLE SELECTION
    function selectRole(card) {

        roleCards.forEach(function (item) {
            item.classList.remove("selected");
        });

        card.classList.add("selected");

        const selectedRole = card.getAttribute("data-role");

        // Update hidden role value
        roleInput.value = selectedRole;

        // Update login button text
        if (selectedRole === "admin") {
            buttonText.textContent = "Sign in as Administrator";
        } else {
            buttonText.textContent = "Sign in as Technician";
        }

        console.log("Selected Role:", selectedRole);
    }

    // Click event
    roleCards.forEach(function (card) {

        card.addEventListener("click", function () {
            selectRole(card);
        });

        // Keyboard support
        card.addEventListener("keydown", function (event) {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                selectRole(card);
            }
        });

    });


    // SHOW / HIDE PASSWORD
    const passwordInput = document.getElementById("password");
    const showPassword = document.getElementById("showPassword");

    showPassword.addEventListener("click", function () {

        if (passwordInput.type === "password") {
            passwordInput.type = "text";
            showPassword.textContent = "HIDE";
        } else {
            passwordInput.type = "password";
            showPassword.textContent = "SHOW";
        }

    });


    // LOGIN
    document.getElementById("loginForm").addEventListener("submit", async function (e) {

        e.preventDefault();

        const email = document.getElementById("email").value;
        const password = passwordInput.value;
        const role = roleInput.value;
        const message = document.getElementById("message");

        message.textContent = "Signing in...";

        try {

            const response = await fetch("backend/login.php", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    email: email,
                    password: password,
                    role: role
                })
            });

            const data = await response.json();

            if (data.success) {
                window.location.href = data.redirect;
            } else {
                message.textContent =
                    data.message || "Invalid email or password.";
            }

        } catch (error) {
            message.textContent = "Unable to connect to server.";
            console.error(error);
        }

    });


    // FORGOT PASSWORD
    document.getElementById("forgotPassword").addEventListener("click", function (e) {
        e.preventDefault();
        alert("Please contact your administrator to reset your password.");
    });

});

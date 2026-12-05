
document.addEventListener("DOMContentLoaded", function () {

    const roleCards = document.querySelectorAll(".role-card");
    const roleInput = document.getElementById("role");
    const buttonText = document.getElementById("buttonText");

    const passwordInput = document.getElementById("password");
    const showPassword = document.getElementById("showPassword");

    const loginForm = document.getElementById("loginForm");
    const message = document.getElementById("message");
    const loginButton = document.getElementById("loginButton");


    // 1. ADMINISTRATOR / TECHNICIAN ROLE SELECTION

    roleCards.forEach(function (card) {

        card.addEventListener("click", function () {

            // Remove previous selection
            roleCards.forEach(function (item) {
                item.classList.remove("selected");
            });

            // Select clicked card
            this.classList.add("selected");

            // Get selected role
            const selectedRole = this.dataset.role;

            // Update hidden input
            roleInput.value = selectedRole;

            // Update button text
            if (selectedRole === "admin") {
                buttonText.textContent = "Sign in as Administrator";
            } else {
                buttonText.textContent = "Sign in as Technician";
            }

            // Clear previous message
            message.textContent = "";

            console.log("Selected Role:", selectedRole);

        });

    });


    // 2. SHOW / HIDE PASSWORD

    showPassword.addEventListener("click", function () {

        if (passwordInput.type === "password") {

            passwordInput.type = "text";
            showPassword.textContent = "HIDE";

        } else {

            passwordInput.type = "password";
            showPassword.textContent = "SHOW";

        }

    });


    // 3. LOGIN FORM SUBMISSION

    loginForm.addEventListener("submit", async function (e) {

        e.preventDefault();

       
        const email = document.getElementById("email").value;
        const password = passwordInput.value;
        const role = roleInput.value;
        const message = document.getElementById("message");


        message.textContent = "Signing in...";
        message.style.color = "#397968";

        loginButton.disabled = true;

        try {

            // If login.html is in the project root:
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

                message.style.color = "#c0392b";
                message.textContent =
                    data.message || "Invalid email or password.";

            }

        } catch (error) {

            console.error("Login error:", error);

            message.style.color = "#c0392b";
            message.textContent =
                "Unable to connect to server. Check your PHP backend.";

        } finally {

            loginButton.disabled = false;

        }

    });


    // 4. FORGOT PASSWORD

    document.getElementById("forgotPassword").addEventListener("click", function (e) {

        e.preventDefault();

        alert("Please contact your administrator to reset your password.");

    });

});

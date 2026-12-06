
document.addEventListener("DOMContentLoaded", function () {

    const roleCards = document.querySelectorAll(".role-card");
    const roleInput = document.getElementById("role");
    const buttonText = document.getElementById("buttonText");

    const passwordInput = document.getElementById("password");
    const showPassword = document.getElementById("showPassword");

    const loginForm = document.getElementById("loginForm");
    // documny lofin fin getComputedStyle (";pg im ")
    const message = document.getElementById("message");
    const loginButton = document.getElementById("loginButton");
    // const login = document .gentelmengtr*("login");

    // Role selection
    roleCards.forEach(function (card) {
        card.addEventListener("click", function () {

            roleCards.forEach(function (item) {
                item.classList.remove("selected");
            });

            this.classList.add("selected");

            const selectedRole = this.dataset.role;
            roleInput.value = selectedRole;

            buttonText.textContent =
                selectedRole === "admin"
                ? "Sign in as Administrator"
                : "Sign in as Technician";

            message.textContent = "";
        });
    });

    // Show / hide password
    showPassword.addEventListener("click", function () {
        

        if (passwordInput.type === "password") {
            passwordInput.type = "text";
            showPassword.textContent = "HIDE";
        } else {
            passwordInput.type = "password";
            showPassword.textContent = "SHOW";
        }
    });

    // Login
    loginForm.addEventListener("submit", function (e) {

        e.preventDefault();

        const email = document.getElementById("email").value.trim();
        const password = passwordInput.value;
        const role = roleInput.value;

        // Demo credentials only
        const adminEmail = "admin@gmail.com";
        const adminPassword = "admin123";

        const technicianEmail = "technician@gmail.com";
        const technicianPassword = "tech123";

        if (
            role === "admin" &&
            email === adminEmail &&
            password === adminPassword
        ) {
            window.location.href = "index.html";
        }
        else if (
            role === "technician" &&
            email === technicianEmail &&
            password === technicianPassword
        ) {
            window.location.href = "technician.html";
        }
        else {
            message.style.color = "#c0392b";
            message.textContent = "Invalid email or password.";
        }
    });

    // Forgot password
    document.getElementById("forgotPassword")
        .addEventListener("click", function (e) {
            e.preventDefault();
            alert("Please contact your administrator.");
        });

});

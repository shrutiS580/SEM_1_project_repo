
const roleCards = document.querySelectorAll(".role-card");

const selectedRole = document.getElementById("selectedRole");
const buttonText = document.getElementById("buttonText");

const passwordInput = document.getElementById("password");
const togglePassword = document.getElementById("togglePassword");

const loginForm = document.getElementById("loginForm");
const formMessage = document.getElementById("formMessage");


// ADMINISTRATOR / TECHNICIAN SELECTION

roleCards.forEach((card) => {

    card.addEventListener("click", () => {

        roleCards.forEach((item) => {
            item.classList.remove("active");
        });

        card.classList.add("active");

        selectedRole.value = card.dataset.role;

        buttonText.textContent =
            "Sign in as " + card.dataset.role;

        formMessage.textContent = "";

    });

});


// SHOW / HIDE PASSWORD

togglePassword.addEventListener("click", () => {

    if (passwordInput.type === "password") {

        passwordInput.type = "text";
        togglePassword.textContent = "HIDE";

    } else {

        passwordInput.type = "password";
        togglePassword.textContent = "SHOW";

    }

});


// FORGOT PASSWORD

document.getElementById("forgotLink")
.addEventListener("click", (event) => {

    event.preventDefault();

    formMessage.textContent =
        "Please contact your system administrator to reset your password.";

});


// LOGIN FORM

loginForm.addEventListener("submit", (event) => {

    event.preventDefault();

    const email = document.getElementById("email").value.trim();

    const password = passwordInput.value;

    const role = selectedRole.value;

    if (!email || !password) {

        formMessage.textContent =
            "Please enter email and password.";

        return;

    }

    if (password.length < 6) {

        formMessage.textContent =
            "Password must contain at least 6 characters.";

        return;

    }

    formMessage.textContent =
        "Form validated for " + role +
        ". Backend authentication is not connected yet.";

});

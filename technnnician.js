
// GET ELEMENTS

const password = document.getElementById("password");

const showPassword = document.getElementById("showPassword");

const form = document.getElementById("technicianForm");

const message = document.getElementById("message");


// SHOW / HIDE PASSWORD

showPassword.addEventListener("click", function () {

    if (password.type === "password") {

        password.type = "text";

        showPassword.textContent = "HIDE";

    } else {

        password.type = "password";

        showPassword.textContent = "SHOW";

    }

});


// FORGOT PASSWORD

document.getElementById("forgotPassword")
.addEventListener("click", function (event) {

    event.preventDefault();

    message.textContent =
        "Please contact your administrator to reset your password.";

});


// TECHNICIAN LOGIN VALIDATION

form.addEventListener("submit", function (event) {

    event.preventDefault();

    const email = document.getElementById("email").value.trim();

    const pass = password.value;

    const remember = document.getElementById("rememberMe").checked;


    // CHECK EMPTY FIELDS

    if (email === "" || pass === "") {

        message.textContent = "Please enter all details.";

        return;

    }


    // CHECK PASSWORD LENGTH

    if (pass.length < 6) {

        message.textContent =
            "Password must contain at least 6 characters.";

        return;

    }


    // FRONTEND VALIDATION

    message.textContent =
        "Login form validated successfully. Backend authentication is not connected yet.";

});

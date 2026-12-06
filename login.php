
<?php
header("Content-Type: application/json");

// Read login details sent from login.js
$data = json_decode(file_get_contents("php://input"), true);

$email = $data["email"] ?? "";
$password = $data["password"] ?? "";
$role = $data["role"] ?? "";

// Check empty fields
if (empty($email) || empty($password) || empty($role)) {
    echo json_encode([
        "success" => false,
        "message" => "Please fill all fields."
    ]);
    exit;
}

/*
  TODO: Connect your database and verify the user's
  email, password and role here.

  Do not allow login based only on non-empty fields.
*/

echo json_encode([
    "success" => false,
    "message" => "Login authentication is not configured yet. Connect your database first."
]);
?>

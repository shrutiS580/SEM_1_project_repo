
from getpass import getpass
from database import get_db_connection
from werkzeug.security import generate_password_hash

ADMIN_NAME = "shruti"

connection = get_db_connection()

if connection is None:
    print("Database connection failed!")
    raise SystemExit

try:
    cursor = connection.cursor()

    cursor.execute(
        "SELECT user_id FROM users WHERE full_name = %s AND role = 'admin'",
        (ADMIN_NAME,)
    )

    admin = cursor.fetchone()

    if not admin:
        print("Administrator account not found!")
        raise SystemExit

    new_password = getpass("Enter your new admin password: ")
    confirm_password = getpass("Confirm your new password: ")

    if new_password != confirm_password:
        print("Passwords do not match!")
        raise SystemExit

    if not new_password or not new_password[0].isupper():
        print("Password must start with an uppercase letter!")
        raise SystemExit

    if not any(not char.isalnum() for char in new_password):
        print("Password must contain at least one special character!")
        raise SystemExit

    password_hash = generate_password_hash(new_password)

    cursor.execute(
        "UPDATE users SET password_hash = %s WHERE user_id = %s",
        (password_hash, admin[0])
    )

    connection.commit()

    print("Admin password changed successfully!")

except Exception as error:
    connection.rollback()
    print("Error:", error)

finally:
    cursor.close()
    connection.close()


from database import get_db_connection
from werkzeug.security import generate_password_hash
from getpass import getpass

def create_user(cursor, full_name, email, password, role):

    cursor.execute(
        "SELECT user_id FROM users WHERE email = %s",
        (email,)
    )

    if cursor.fetchone():
        print(f"Account already exists: {email}")
        return

    password_hash = generate_password_hash(password)

    cursor.execute(
        """
        INSERT INTO users (full_name, email, password_hash, role)
        VALUES (%s, %s, %s, %s)
        """,
        (full_name, email, password_hash, role)
    )

    print(f"{role.capitalize()} account created successfully!")


connection = get_db_connection()

if connection is None:
    print("Database connection failed. Check your MySQL settings.")
else:
    try:
        cursor = connection.cursor()

        print("\n===== MaintainIQ Account Setup =====")

        print("\n--- Administrator Account ---")
        admin_name = input("Admin full name: ").strip()
        admin_email = input("Admin email: ").strip()
        admin_password = getpass("Admin password: ")

        print("\n--- Technician Account ---")
        tech_name = input("Technician full name: ").strip()
        tech_email = input("Technician email: ").strip()
        tech_password = getpass("Technician password: ")

        if not all([
            admin_name, admin_email, admin_password,
            tech_name, tech_email, tech_password
        ]):
            raise ValueError("All fields are required.")

        if admin_email.lower() == tech_email.lower():
            raise ValueError("Admin and technician emails must be different.")

        connection.start_transaction()

        create_user(
            cursor, admin_name, admin_email,
            admin_password, "admin"
        )

        create_user(
            cursor, tech_name, tech_email,
            tech_password, "technician"
        )

        connection.commit()
        print("\nAccount setup completed!")

    except Exception as error:
        connection.rollback()
        print("Error:", error)

    finally:
        cursor.close()
        connection.close()

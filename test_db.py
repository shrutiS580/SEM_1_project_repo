
from database import get_db_connection

connection = get_db_connection()

if connection:
    print("SUCCESS! MaintainIQ connected to MySQL.")

    cursor = connection.cursor()
    cursor.execute("SELECT DATABASE()")

    result = cursor.fetchone()
    print("Connected Database:", result[0])

    cursor.close()
    connection.close()
else:
    print("Database connection failed.")

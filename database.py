
import mysql.connector
import os

def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password=os.getenv("MYSQL_PASSWORD"),
            database="maintainiq",
            port=3306
        )

        if connection.is_connected():
            return connection

    except mysql.connector.Error as error:
        print("MySQL Connection Error:", error)

    return None

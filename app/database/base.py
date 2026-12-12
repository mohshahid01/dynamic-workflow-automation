from sqlalchemy import text
from app.database.connection import engine


def check_database_connection():

    try:

        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT 1")
            )

            print("Database connection successful!")

            print("Result:", result.scalar())

            return True

    except Exception as error:

        print("Database connection failed!")

        print("Error:", error)

        return False

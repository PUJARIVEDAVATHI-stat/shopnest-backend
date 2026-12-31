# Central PostgreSQL connection configuration used by repositories. The shared copy
# replaces the original hard-coded password with a placeholder.

import psycopg2


DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "shopnest_db",
    "user": "postgres",
    "password": os.getenv("DB_PASSWORD")
}


# Call psycopg2.connect with DB_CONFIG and return the open connection. On any exception
# print an error and return None. Callers own cursors, transactions and connection
# cleanup; a None result is not explicitly checked by most callers.
def get_connection():
    """
    Returns a PostgreSQL database connection.
    """
    try:
        connection = psycopg2.connect(**DB_CONFIG)
        return connection

    except Exception as error:
        print(f"Database Connection Error: {error}")
        return None
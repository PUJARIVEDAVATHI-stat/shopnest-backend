from getpass import getpass

from database.db import get_connection
from auth.password import hash_password


def create_admin():

    email = input("Enter admin email: ").strip().lower()
    password = getpass("Enter admin password: ")

    if not email or "@" not in email:
        print("Enter a valid email")
        return

    if len(password) < 12 or len(password.encode("utf-8")) > 72:
        print("Use a password with at least 12 characters and at most 72 bytes")
        return

    password_hash = hash_password(password)

    conn = get_connection()

    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:

                cursor.execute("""
                    SELECT role_id
                    FROM shopnest.role
                    WHERE role_name = 'Admin'
                """)

                role = cursor.fetchone()

                if not role:
                    raise ValueError("Admin role not found")

                role_id = role[0]

                cursor.execute("""
                    SELECT user_id
                    FROM shopnest.users
                    WHERE LOWER(email) = %s
                """, (email,))

                if cursor.fetchone():
                    print("Email already exists. Use a separate admin email.")
                    return

                cursor.execute("""
                    INSERT INTO shopnest.users (
                        role_id,
                        first_name,
                        last_name,
                        email,
                        password_hash,
                        is_active
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, TRUE
                    )
                    RETURNING user_id
                """, (
                    role_id,
                    "ShopNest",
                    "Admin",
                    email,
                    password_hash
                ))

                user_id = cursor.fetchone()[0]

        print("Admin created successfully")
        print("Admin User ID:", user_id)

    except Exception as e:
        print("Unable to create admin:", e)

    finally:
        conn.close()


if __name__ == "__main__":
    create_admin()
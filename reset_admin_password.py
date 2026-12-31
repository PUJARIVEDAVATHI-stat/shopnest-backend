from getpass import getpass

from database.db import get_connection
from auth.password import hash_password, verify_password


def reset_admin_password():

    email = input("Enter admin email: ").strip().lower()

    password = getpass("Enter new password: ")
    confirm_password = getpass("Confirm new password: ")

    if password != confirm_password:
        print("Passwords do not match")
        return

    if len(password) < 12 or len(password.encode("utf-8")) > 72:
        print("Use at least 12 characters and at most 72 bytes")
        return

    password_hash = hash_password(password)

    conn = get_connection()

    if conn is None:
        print("Database connection failed")
        return

    try:
        with conn:
            with conn.cursor() as cursor:

                cursor.execute("""
                    UPDATE shopnest.users u
                    SET password_hash = %s
                    FROM shopnest.role r
                    WHERE u.role_id = r.role_id
                      AND r.role_name = 'Admin'
                      AND LOWER(u.email) = %s
                      AND u.is_active = TRUE
                    RETURNING u.user_id, u.password_hash;
                """, (password_hash, email))

                rows = cursor.fetchall()

                if len(rows) != 1:
                    raise ValueError("Expected exactly one active Admin account")

                if not verify_password(password, rows[0][1]):
                    raise ValueError("Password verification failed")

        print("Admin password reset successfully")

    except Exception as e:
        print("Password reset failed:", e)

    finally:
        conn.close()


if __name__ == "__main__":
    reset_admin_password()
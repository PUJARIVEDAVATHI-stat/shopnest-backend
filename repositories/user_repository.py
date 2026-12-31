# SQL operations on shopnest.users joined to shopnest.role. Parameterized values keep user
# input separate from SQL. Writes commit or roll back; all functions close resources in
# finally.


from database.db import get_connection
from utils.logger import logger


# Trim email and perform a case-insensitive lookup with role join. Return a ten-column
# tuple including password hash and active flag, or failure if missing/error. Used by
# admin authentication and the service wrapper.
def get_user_by_email(email):
    """Retrieve a user by email, including their role information."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT
                u.user_id,
                u.role_id,
                r.role_name,
                u.first_name,
                u.last_name,
                u.email,
                u.password_hash,
                u.phone,
                u.is_active,
                u.created_at
            FROM shopnest.users u
            INNER JOIN shopnest.role r
                ON u.role_id = r.role_id
            WHERE LOWER(u.email) = LOWER(%s)
        """

        cursor.execute(query, (email.strip(),))
        data = cursor.fetchone()

        if not data:
            return {
                "succeed": False,
                "message": "User not found"
            }

        return {
            "succeed": True,
            "data": data
        }

    except Exception:
        logger.exception("Unable to retrieve user by email")
        return {
            "succeed": False,
            "message": "Unable to process user request"
        }

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# Look up exact phone restricted to role_id=2. Return the same ten-column tuple or
# failure. The user service checks is_active and decides whether to create a customer.
def get_user_by_phone(phone):
    """Retrieve an existing customer by mobile number."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT
                u.user_id,
                u.role_id,
                r.role_name,
                u.first_name,
                u.last_name,
                u.email,
                u.password_hash,
                u.phone,
                u.is_active,
                u.created_at
            FROM shopnest.users u
            INNER JOIN shopnest.role r
                ON u.role_id = r.role_id
            WHERE u.phone = %s
              AND u.role_id = 2
        """

        cursor.execute(query, (phone,))
        data = cursor.fetchone()

        if not data:
            return {
                "succeed": False,
                "message": "Customer not found"
            }

        return {
            "succeed": True,
            "data": data
        }

    except Exception:
        logger.exception("Unable to retrieve customer by phone")
        return {
            "succeed": False,
            "message": "Unable to process customer request"
        }

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# Insert role 2, names New/Customer, null email/password hash, verified phone and
# active=true. Read generated user_id, commit and return it. Called only after OTP
# verification by the intended service flow; the repository itself does not verify OTP.
def create_customer_by_phone(phone):
    """Create a new customer account using a verified mobile number."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO shopnest.users (
                role_id,
                first_name,
                last_name,
                email,
                password_hash,
                phone,
                is_active
            )
            VALUES (
                2,
                'New',
                'Customer',
                NULL,
                NULL,
                %s,
                TRUE
            )
            RETURNING user_id
        """

        cursor.execute(query, (phone,))
        user_id = cursor.fetchone()[0]

        conn.commit()

        return {
            "succeed": True,
            "data": {
                "user_id": user_id
            }
        }

    except Exception:
        if conn:
            conn.rollback()

        logger.exception("Unable to create customer account")

        return {
            "succeed": False,
            "message": "Unable to create customer account"
        }

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# Insert a role-2 active account with supplied names, email, already-hashed password and
# optional phone. Return generated user_id after commit; rollback on failure. Retained
# from email registration but not called by the current service.
def create_user(
    first_name,
    last_name,
    email,
    password_hash,
    phone=None
):
    """Retain the existing email/password registration operation."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO shopnest.users (
                role_id,
                first_name,
                last_name,
                email,
                password_hash,
                phone,
                is_active
            )
            VALUES (2, %s, %s, %s, %s, %s, TRUE)
            RETURNING user_id
        """

        cursor.execute(
            query,
            (
                first_name,
                last_name,
                email,
                password_hash,
                phone
            )
        )

        user_id = cursor.fetchone()[0]
        conn.commit()

        return {
            "succeed": True,
            "data": {"user_id": user_id}
        }

    except Exception:
        if conn:
            conn.rollback()

        logger.exception("Unable to create user")

        return {
            "succeed": False,
            "message": "Unable to create user"
        }

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# Select nine fields for the supplied user ID restricted to role 2, reject missing or
# inactive rows (index 7), and return the tuple. Used by session validation through
# user_service.
def get_customer_by_id(user_id):
    """Retrieve an active customer using their user ID."""

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT
                u.user_id,
                u.role_id,
                r.role_name,
                u.first_name,
                u.last_name,
                u.email,
                u.phone,
                u.is_active,
                u.created_at
            FROM shopnest.users u
            INNER JOIN shopnest.role r
                ON u.role_id = r.role_id
            WHERE u.user_id = %s
              AND u.role_id = 2
        """

        cursor.execute(query, (user_id,))
        data = cursor.fetchone()

        if not data:
            return {
                "succeed": False,
                "message": "Customer not found"
            }

        if not data[7]:
            return {
                "succeed": False,
                "message": "Customer account is inactive"
            }

        return {
            "succeed": True,
            "data": data
        }

    except Exception:
        logger.exception("Unable to retrieve customer by ID")
        return {
            "succeed": False,
            "message": "Unable to retrieve customer"
        }

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
            
def is_active_admin(user_id):
    conn = None
    cursor = None

    try:
        conn = get_connection()

        if conn is None:
            return False

        cursor = conn.cursor()

        cursor.execute("""
            SELECT EXISTS (
                SELECT 1
                FROM shopnest.users u
                INNER JOIN shopnest.role r
                    ON u.role_id = r.role_id
                WHERE u.user_id = %s
                  AND r.role_name = 'Admin'
                  AND u.is_active = TRUE
            );
        """, (user_id,))

        return cursor.fetchone()[0]

    except Exception:
        logger.exception("Unable to verify admin")
        return False

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()           

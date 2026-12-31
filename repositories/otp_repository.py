# SQL persistence for legacy OTP records in shopnest.otp_verifications. Each function
# opens its own connection and closes cursor/connection in finally.


from database.db import get_connection
from utils.logger import logger


# Mark all previous unused OTPs for the phone consumed, insert the new phone/hash/expiry,
# retrieve otp_id and commit both writes together. Roll back and log on exception; return
# succeed/data or failure message.
def save_otp(phone, otp_hash, expires_at):
    """Save a new OTP and invalidate previous unused OTPs."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE shopnest.otp_verifications
            SET consumed_at = CURRENT_TIMESTAMP
            WHERE phone = %s
              AND consumed_at IS NULL
            """,
            (phone,)
        )

        cursor.execute(
            """
            INSERT INTO shopnest.otp_verifications
                (phone, otp_hash, expires_at)
            VALUES (%s, %s, %s)
            RETURNING otp_id
            """,
            (phone, otp_hash, expires_at)
        )

        otp_id = cursor.fetchone()[0]
        conn.commit()

        return {
            "succeed": True,
            "data": {"otp_id": otp_id}
        }

    except Exception:
        if conn:
            conn.rollback()

        logger.exception("Unable to save OTP")
        return {
            "succeed": False,
            "message": "Unable to save OTP"
        }

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# Select newest unconsumed record for phone ordered by created_at and otp_id descending.
# Return tuple (otp_id, otp_hash, expires_at, attempts), or failure if missing/error. Used
# for resend cooldown and verification.
def get_latest_otp(phone):
    """Retrieve the latest unused OTP for a phone number."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT otp_id, otp_hash, expires_at, attempts
            FROM shopnest.otp_verifications
            WHERE phone = %s
              AND consumed_at IS NULL
            ORDER BY created_at DESC, otp_id DESC
            LIMIT 1
            """,
            (phone,)
        )

        data = cursor.fetchone()

        if not data:
            return {
                "succeed": False,
                "message": "OTP not found"
            }

        return {
            "succeed": True,
            "data": data
        }

    except Exception:
        logger.exception("Unable to retrieve OTP")
        return {
            "succeed": False,
            "message": "Unable to retrieve OTP"
        }

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# Update attempts by one for the supplied unconsumed otp_id and commit. Return success or
# rollback/log on exception. The function does not check rowcount; the verification
# service ignores its result.
def increment_otp_attempts(otp_id):
    """Increment incorrect verification attempts."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE shopnest.otp_verifications
            SET attempts = attempts + 1
            WHERE otp_id = %s
              AND consumed_at IS NULL
            """,
            (otp_id,)
        )

        conn.commit()

        return {"succeed": True}

    except Exception:
        if conn:
            conn.rollback()

        logger.exception("Unable to update OTP attempts")
        return {"succeed": False}

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# Set consumed_at for the supplied ID only if still unused, commit, and return succeed
# only when exactly one row changed. This prevents a second successful consumption of the
# same record. Roll back on error.
def consume_otp(otp_id):
    """Mark an OTP as used after successful verification."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE shopnest.otp_verifications
            SET consumed_at = CURRENT_TIMESTAMP
            WHERE otp_id = %s
              AND consumed_at IS NULL
            """,
            (otp_id,)
        )

        updated = cursor.rowcount
        conn.commit()

        return {
            "succeed": updated == 1
        }

    except Exception:
        if conn:
            conn.rollback()

        logger.exception("Unable to consume OTP")
        return {"succeed": False}

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

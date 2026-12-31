# Legacy local OTP orchestration. Constants: five-minute expiry, 60-second resend cooldown
# and five attempts. This is distinct from the current widget path.


import os
import hmac
import hashlib
import secrets
import re

from datetime import datetime, timedelta

from repositories.otp_repository import (
    save_otp,
    get_latest_otp,
    increment_otp_attempts,
    consume_otp
)

from services.user_service import (
    get_or_create_customer_by_phone,
    generate_customer_access_token
)

from integrations.sms_service import send_sms


OTP_EXPIRY_MINUTES = 5
OTP_RESEND_SECONDS = 60
MAX_OTP_ATTEMPTS = 5


# Remove non-digits, strip 91 from a 12-digit Indian number, require ten digits beginning
# 6/7/8/9 and return normalized digits; raise ValueError otherwise.
def normalize_phone(phone):
    """Normalize Indian mobile numbers to 10 digits."""

    if not phone:
        raise ValueError("Mobile number is required")

    digits = re.sub(r"\D", "", phone)

    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]

    if len(digits) != 10 or digits[0] not in "6789":
        raise ValueError("Enter a valid Indian mobile number")

    return digits


# Read OTP_SECRET, require configuration and compute HMAC-SHA256 over phone:otp. Return
# hexadecimal digest so the database need not store the raw OTP.
def hash_otp(phone, otp):
    """Create an HMAC hash so OTPs are not stored in plain text."""

    secret = os.getenv("OTP_SECRET")

    if not secret:
        raise RuntimeError("OTP_SECRET is not configured")

    message = f"{phone}:{otp}"

    return hmac.new(
        secret.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()


# Normalize phone; call otp_repository.get_latest_otp and infer creation time from expiry
# minus five minutes to enforce cooldown. Generate four digits with secrets.randbelow,
# hash, calculate expiry and save via save_otp. Only after save succeeds call
# integrations.sms_service.send_sms with 91-prefixed phone. Return succeed/message; handle
# validation and unexpected failures. Failed SMS leaves the saved OTP record.
def send_login_otp(phone):
    """Generate and send a four-digit login OTP."""

    try:
        phone = normalize_phone(phone)

        # Check resend cooldown.
        latest = get_latest_otp(phone)

        if latest["succeed"]:
            otp_record = latest["data"]
            created_at = otp_record[2] - timedelta(
                minutes=OTP_EXPIRY_MINUTES
            )

            remaining = (
                created_at + timedelta(seconds=OTP_RESEND_SECONDS)
                - datetime.now()
            ).total_seconds()

            if remaining > 0:
                return {
                    "succeed": False,
                    "message": (
                        f"Please wait {int(remaining) + 1} seconds "
                        "before requesting another OTP"
                    )
                }

        # Generate cryptographically secure four-digit OTP.
        otp = f"{secrets.randbelow(10000):04d}"

        otp_hash = hash_otp(phone, otp)

        expires_at = datetime.now() + timedelta(
            minutes=OTP_EXPIRY_MINUTES
        )

        # Save OTP before sending SMS.
        result = save_otp(
            phone=phone,
            otp_hash=otp_hash,
            expires_at=expires_at
        )

        if not result["succeed"]:
            return result

        # MSG91 receives the OTP as the SMS template variable.
        sms_result = send_sms(
            phone=f"91{phone}",
            message=otp
        )

        if not sms_result["succeed"]:
            return {
                "succeed": False,
                "message": sms_result["message"]
            }

        return {
            "succeed": True,
            "message": "OTP sent successfully"
        }

    except ValueError as error:
        return {
            "succeed": False,
            "message": str(error)
        }

    except Exception:
        from utils.logger import logger
        logger.exception("OTP sending failed")

        return {
            "succeed": False,
            "message": "Unable to send OTP"
        }


# Normalize phone and require four digits; fetch latest unused record, enforce attempt
# limit and expiry, compute hash and compare with hmac.compare_digest. On mismatch call
# increment_otp_attempts. On match call consume_otp before
# user_service.get_or_create_customer_by_phone and generate_customer_access_token. Return
# customer fields and JWT or a failure dictionary.
def verify_login_otp(phone, otp):
    """Verify OTP and authenticate or create the customer."""

    try:
        phone = normalize_phone(phone)

        if not otp or not re.fullmatch(r"\d{4}", otp):
            return {
                "succeed": False,
                "message": "Enter a valid four-digit OTP"
            }

        result = get_latest_otp(phone)

        if not result["succeed"]:
            return {
                "succeed": False,
                "message": "OTP not found. Please request a new OTP."
            }

        otp_record = result["data"]

        otp_id = otp_record[0]
        stored_hash = otp_record[1]
        expires_at = otp_record[2]
        attempts = otp_record[3]

        if attempts >= MAX_OTP_ATTEMPTS:
            return {
                "succeed": False,
                "message": "Maximum OTP attempts exceeded"
            }

        if datetime.now() > expires_at:
            return {
                "succeed": False,
                "message": "OTP expired. Please request a new OTP."
            }

        submitted_hash = hash_otp(phone, otp)

        if not hmac.compare_digest(stored_hash, submitted_hash):
            increment_otp_attempts(otp_id)

            return {
                "succeed": False,
                "message": "Incorrect OTP"
            }

        # Consume OTP before creating or authenticating the customer.
        consumed = consume_otp(otp_id)

        if not consumed["succeed"]:
            return {
                "succeed": False,
                "message": "OTP has already been used"
            }

        # Create a customer only after successful OTP verification.
        customer_result = get_or_create_customer_by_phone(phone)

        if not customer_result["succeed"]:
            return customer_result

        user = customer_result["data"]

        access_token = generate_customer_access_token(user)

        return {
            "succeed": True,
            "data": {
                "user_id": user["user_id"],
                "role_id": user["role_id"],
                "role_name": user["role_name"],
                "first_name": user["first_name"],
                "last_name": user["last_name"],
                "email": user["email"],
                "phone": user["phone"],
                "access_token": access_token
            }
        }

    except ValueError as error:
        return {
            "succeed": False,
            "message": str(error)
        }

    except Exception:
        from utils.logger import logger
        logger.exception("OTP verification failed")

        return {
            "succeed": False,
            "message": "Unable to verify OTP"
        }

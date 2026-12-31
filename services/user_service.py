# Business rules for admin authentication, verified customer account creation and session
# restoration.


from repositories.user_repository import (
    get_user_by_email as repo_get_user_by_email,
    get_user_by_phone as repo_get_user_by_phone,
    create_customer_by_phone as repo_create_customer_by_phone,
    get_customer_by_id as repo_get_customer_by_id
)

from auth.password import verify_password
from auth.jwt import create_access_token
from auth.jwt import decode_access_token


# Forward email unchanged to repositories.user_repository.get_user_by_email via
# repo_get_user_by_email and return its result. No current resolver uses this wrapper
# directly.
def get_user_by_email(email):
    return repo_get_user_by_email(email)


# Require email/password, trim and lowercase email, fetch user via repo_get_user_by_email,
# require role ID 1, active account and stored hash, then call
# auth.password.verify_password. Generate JWT with auth.jwt.create_access_token and map
# tuple fields to a dictionary. All credential failures use a generic message.
def authenticate_admin(email, password):
    """Authenticate an admin using email and password."""

    if not email or not password:
        return {
            "succeed": False,
            "message": "Email and password are required"
        }

    email = email.strip().lower()

    result = repo_get_user_by_email(email)

    if not result["succeed"]:
        return {
            "succeed": False,
            "message": "Invalid email or password"
        }

    user = result["data"]

    # Database tuple:
    # 0 user_id, 1 role_id, 2 role_name, 3 first_name,
    # 4 last_name, 5 email, 6 password_hash, 7 phone,
    # 8 is_active, 9 created_at

    if user[1] != 1:
        return {
            "succeed": False,
            "message": "Invalid email or password"
        }

    if not user[8] or not user[6]:
        return {
            "succeed": False,
            "message": "Invalid email or password"
        }

    if not verify_password(password, user[6]):
        return {
            "succeed": False,
            "message": "Invalid email or password"
        }

    access_token = create_access_token(
        user_id=user[0],
        role_id=user[1],
        role_name=user[2]
    )

    return {
        "succeed": True,
        "data": {
            "user_id": user[0],
            "role_id": user[1],
            "role_name": user[2],
            "first_name": user[3],
            "last_name": user[4],
            "email": user[5],
            "phone": user[7],
            "access_token": access_token
        }
    }


# Reject missing/blank phone and length over 20, trim it, and look up role-2 user via
# repo_get_user_by_phone. Reject inactive existing accounts; map existing tuple into
# identity fields. On any unsuccessful lookup call repo_create_customer_by_phone and
# return default New Customer identity if successful. Intended only after OTP
# verification; current code does not distinguish lookup errors from not-found.
def get_or_create_customer_by_phone(phone):
    """Find an existing customer or create a new customer."""

    if not phone:
        return {
            "succeed": False,
            "message": "Mobile number is required"
        }

    phone = phone.strip()

    if not phone:
        return {
            "succeed": False,
            "message": "Mobile number is required"
        }

    if len(phone) > 20:
        return {
            "succeed": False,
            "message": "Invalid mobile number"
        }

    result = repo_get_user_by_phone(phone)

    if result["succeed"]:
        user = result["data"]

        if not user[8]:
            return {
                "succeed": False,
                "message": "Account is inactive"
            }

        return {
            "succeed": True,
            "data": {
                "user_id": user[0],
                "role_id": user[1],
                "role_name": user[2],
                "first_name": user[3],
                "last_name": user[4],
                "email": user[5],
                "phone": user[7]
            }
        }

    # Only create an account when the customer does not exist.
    # This function must only be called AFTER OTP verification.
    create_result = repo_create_customer_by_phone(phone)

    if not create_result["succeed"]:
        return create_result

    return {
        "succeed": True,
        "data": {
            "user_id": create_result["data"]["user_id"],
            "role_id": 2,
            "role_name": "Customer",
            "first_name": "New",
            "last_name": "Customer",
            "email": None,
            "phone": phone
        }
    }


# Extract user_id, role_id and role_name from the user dictionary and forward to
# auth.jwt.create_access_token. Return the signed token to either OTP flow.
def generate_customer_access_token(user):
    """Generate JWT after successful customer OTP verification."""

    access_token = create_access_token(
        user_id=user["user_id"],
        role_id=user["role_id"],
        role_name=user["role_name"]
    )

    return access_token

# Call repo_get_customer_by_id, propagate failure and map the first seven tuple fields to
# named identity/contact fields. Repository checks active customer status.
def get_customer_by_id(user_id):
    """Retrieve an active customer for session validation."""

    result = repo_get_customer_by_id(user_id)

    if not result["succeed"]:
        return result

    user = result["data"]

    return {
        "succeed": True,
        "data": {
            "user_id": user[0],
            "role_id": user[1],
            "role_name": user[2],
            "first_name": user[3],
            "last_name": user[4],
            "email": user[5],
            "phone": user[6]
        }
    }
    
# Reject missing token, call auth.jwt.decode_access_token and propagate failure. Convert
# sub and role_id to integers, reject malformed claims and roles other than 2, then call
# local get_customer_by_id to reload the active customer. Return its result without
# issuing a new JWT.
def validate_customer_session(token):
    """Validate a ShopNest JWT and retrieve its active customer."""

    if not token:
        return {
            "succeed": False,
            "message": "Authentication token is required"
        }

    token_result = decode_access_token(token)

    if not token_result["succeed"]:
        return token_result

    payload = token_result["data"]

    try:
        user_id = int(payload.get("sub"))
        role_id = int(payload.get("role_id"))
    except (TypeError, ValueError):
        return {
            "succeed": False,
            "message": "Invalid authentication token"
        }

    if role_id != 2:
        return {
            "succeed": False,
            "message": "Customer access only"
        }

    return get_customer_by_id(user_id)    
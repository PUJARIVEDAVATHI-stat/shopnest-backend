# Converts JWT claims into request identity and provides reusable authorization guards.

from auth.jwt import decode_access_token
from repositories.user_repository import is_active_admin


# Reject a missing token, then call auth.jwt.decode_access_token. Propagate decoding
# failures; on success convert sub to an integer and expose user_id, role_id and
# role_name. This checks token claims, not current database account status.
def get_current_user(token: str):
    if not token:
        return {
            "succeed": False,
            "message": "Authentication token is required"
        }

    result = decode_access_token(token)

    if not result["succeed"]:
        return result

    payload = result["data"]

    return {
        "succeed": True,
        "data": {
            "user_id": int(payload["sub"]),
            "role_id": payload["role_id"],
            "role_name": payload["role_name"]
        }
    }


# Read current_user from info.context, raise ValueError if absent or unsuccessful,
# otherwise return its data dictionary. Product query resolvers use this before accessing
# catalog services.
def require_authenticated_user(info):
    context = info.context

    current_user = context.get("current_user")

    if not current_user or not current_user["succeed"]:
        raise ValueError(
            current_user["message"]
            if current_user
            else "Authentication required"
        )

    return current_user["data"]


# Call require_authenticated_user first, then compare role_name against allowed_roles.
# Raise ValueError for a disallowed role; return the identity otherwise. No current
# resolver calls this helper.
def require_role(info, allowed_roles: list[str]):
    user = require_authenticated_user(info)

    if user["role_name"] not in allowed_roles:
        raise ValueError("You do not have permission to access this resource")

    return user

def require_admin(info):
    user = require_role(info, ["Admin"])

    if not is_active_admin(user["user_id"]):
        raise ValueError(
            "You do not have permission to perform this action"
        )

    return user
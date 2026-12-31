# External verification adapter for the MSG91 widget; keeps the provider authentication
# key on the backend.


import os
import requests


MSG91_VERIFY_URL = (
    "https://control.msg91.com/api/v5/widget/verifyAccessToken"
)


# Read MSG91_AUTH_KEY, reject missing configuration or blank token, and POST JSON
# containing authkey and access-token to the widget verification endpoint with a 15-second
# timeout. Check HTTP status, parse a dictionary, require type=success and a digit-only
# message as the verified phone. Return success/phone. Network failures become
# RuntimeError; the broad ValueError handler also relabels provider rejection or invalid
# phone as invalid JSON. The resolver performs the final ten-digit check.
def verify_msg91_access_token(access_token: str) -> dict:
    """
    Validate an OTP Widget access token with MSG91.
    Returns MSG91's response as a dictionary.
    """

    auth_key = os.getenv("MSG91_AUTH_KEY")

    if not auth_key:
        raise RuntimeError("MSG91_AUTH_KEY is not configured.")

    if not access_token or not access_token.strip():
        raise ValueError("MSG91 access token is required.")

    headers = {
    "Accept": "application/json",
    "Content-Type": "application/json",
}

    payload = {
        "authkey": auth_key,
        "access-token": access_token.strip(),
    }

    try:
        response = requests.post(
            MSG91_VERIFY_URL,
            headers=headers,
            json=payload,
            timeout=15,
        )

        response.raise_for_status()

        result = response.json()

        if not isinstance(result, dict):
            raise RuntimeError("Unexpected response from MSG91.")
        if result.get("type") != "success":
            raise ValueError("MSG91 token verification failed.")
        verified_phone = result.get("message")

        if not isinstance(verified_phone, str) or not verified_phone.isdigit():
            raise ValueError("MSG91 returned an invalid phone number.")


        return {
    "success": True,
    "phone": verified_phone
}

    except requests.RequestException as error:
        raise RuntimeError(
            "Unable to contact MSG91 for token verification."
        ) from error

    except ValueError as error:
        raise RuntimeError(
            "MSG91 returned an invalid JSON response."
        ) from error

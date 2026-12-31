# Legacy SMS delivery adapter, separate from widget token verification.


import os
import requests


# Read MSG91_AUTH_KEY, MSG91_TEMPLATE_ID and MSG91_SENDER_ID; return failure if any is
# missing. POST the template ID and recipient mobile/OTP variable to MSG91 flow endpoint
# with a 15-second timeout. Return succeed/message after HTTP success, or failure for
# requests exceptions. Sender ID is checked but not included in the request; HTTP success
# does not prove delivery.
def send_sms(phone, message):
    """
    Send SMS using MSG91.
    Never report success when the provider is not configured.
    """

    auth_key = os.getenv("MSG91_AUTH_KEY")
    template_id = os.getenv("MSG91_TEMPLATE_ID")
    sender_id = os.getenv("MSG91_SENDER_ID")

    if not auth_key or not template_id or not sender_id:
        return {
            "succeed": False,
            "message": "SMS provider is not configured"
        }

    try:
        response = requests.post(
            "https://control.msg91.com/api/v5/flow/",
            headers={
                "authkey": auth_key,
                "Content-Type": "application/json"
            },
            json={
                "template_id": template_id,
                "recipients": [
                    {
                        "mobiles": phone,
                        "OTP": message
                    }
                ]
            },
            timeout=15
        )

        response.raise_for_status()

        return {
            "succeed": True,
            "message": "SMS request submitted"
        }

    except requests.RequestException:
        return {
            "succeed": False,
            "message": "Unable to send SMS"
        }

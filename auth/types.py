# Strawberry response contracts used by auth.mutations. Fields typed with | None are
# nullable; token appears only in login responses.


import strawberry


# Admin identity, required email, optional last name/phone and access token.
@strawberry.type
class AdminLoginResponse:
    user_id: int
    role_id: int
    role_name: str
    first_name: str
    last_name: str | None
    email: str
    phone: str | None
    access_token: str


# Boolean success and human-readable message for legacy OTP sending.
@strawberry.type
class SendOtpResponse:
    success: bool
    message: str


# Customer identity, required phone, optional last name/email and access token.
@strawberry.type
class CustomerLoginResponse:
    user_id: int
    role_id: int
    role_name: str
    first_name: str
    last_name: str | None
    email: str | None
    phone: str
    access_token: str


# Same customer identity/contact fields without access token; used when restoring a
# session.
@strawberry.type
class CustomerSessionResponse:
    user_id: int
    role_id: int
    role_name: str
    first_name: str
    last_name: str | None
    email: str | None
    phone: str

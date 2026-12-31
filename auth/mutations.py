# GraphQL write/action entry points. Strawberry exposes snake_case names as camelCase by
# default. Resolvers translate service dictionaries into typed responses.


import strawberry

from auth.types import (
    AdminLoginResponse,
    SendOtpResponse,
    CustomerLoginResponse,
    CustomerSessionResponse,
)

from services.user_service import (
    authenticate_admin,
    get_or_create_customer_by_phone,
    generate_customer_access_token,
    validate_customer_session
)

from services.otp_service import (
    send_login_otp,
    verify_login_otp
)

from integrations.msg91_service import verify_msg91_access_token


@strawberry.type
class Mutation:

    # OWNER LOGIN
    # Pass email and password to services.user_service.authenticate_admin. Raise
    # ValueError on failure; otherwise map identity, contact fields and JWT into
    # AdminLoginResponse.
    @strawberry.mutation
    def admin_login(
        self,
        email: str,
        password: str
    ) -> AdminLoginResponse:

        result = authenticate_admin(email, password)

        if not result["succeed"]:
            raise ValueError(result["message"])

        user = result["data"]

        return AdminLoginResponse(
            user_id=user["user_id"],
            role_id=user["role_id"],
            role_name=user["role_name"],
            first_name=user["first_name"],
            last_name=user["last_name"],
            email=user["email"],
            phone=user["phone"],
            access_token=user["access_token"]
        )

    # CUSTOMER: SEND OTP (LEGACY LOCAL OTP FLOW)
    # Call services.otp_service.send_login_otp with phone. Map succeed to success and
    # preserve message in SendOtpResponse. This is the legacy locally generated OTP path,
    # not the widget login.
    @strawberry.mutation
    def send_login_otp(
        self,
        phone: str
    ) -> SendOtpResponse:

        result = send_login_otp(phone)

        return SendOtpResponse(
            success=result["succeed"],
            message=result["message"]
        )

    # CUSTOMER: VERIFY OTP (LEGACY LOCAL OTP FLOW)
    # Call services.otp_service.verify_login_otp with phone and four-digit OTP. Raise
    # ValueError on failure; map the returned customer and token into
    # CustomerLoginResponse.
    @strawberry.mutation
    def verify_login_otp(
        self,
        phone: str,
        otp: str
    ) -> CustomerLoginResponse:

        result = verify_login_otp(phone, otp)

        if not result["succeed"]:
            raise ValueError(result["message"])

        user = result["data"]

        return CustomerLoginResponse(
            user_id=user["user_id"],
            role_id=user["role_id"],
            role_name=user["role_name"],
            first_name=user["first_name"],
            last_name=user["last_name"],
            email=user["email"],
            phone=user["phone"],
            access_token=user["access_token"]
        )

    # CUSTOMER: MSG91 VERIFIED LOGIN
    # Call integrations.msg91_service.verify_msg91_access_token with the widget token. Use
    # the verified phone, remove a 91 prefix only for a 12-digit number, reject anything
    # other than ten digits, then call user_service.get_or_create_customer_by_phone. On
    # success call generate_customer_access_token and map customer data plus ShopNest JWT
    # to CustomerLoginResponse. Never trust a separately supplied phone for this flow.
    @strawberry.mutation
    def login_customer_with_msg91(
        self,
        access_token: str
    ) -> CustomerLoginResponse:

        verification = verify_msg91_access_token(access_token)

        phone = verification["phone"]

        # MSG91 returns the country code with the number.
        # ShopNest stores Indian customer numbers as 10 digits.
        if phone.startswith("91") and len(phone) == 12:
            phone = phone[2:]

        if len(phone) != 10 or not phone.isdigit():
            raise ValueError("MSG91 returned an invalid mobile number.")

        result = get_or_create_customer_by_phone(phone)

        if not result["succeed"]:
            raise ValueError(result["message"])

        user = result["data"]

        user["access_token"] = generate_customer_access_token(user)

        return CustomerLoginResponse(
            user_id=user["user_id"],
            role_id=user["role_id"],
            role_name=user["role_name"],
            first_name=user["first_name"],
            last_name=user["last_name"],
            email=user["email"],
            phone=user["phone"],
            access_token=user["access_token"]
        )

    # Pass the supplied ShopNest JWT to services.user_service.validate_customer_session.
    # Raise ValueError on failure and map the active customer into
    # CustomerSessionResponse, which deliberately has no new token.
    @strawberry.mutation
    def validate_customer_session(
        self,
        token: str
    ) -> CustomerSessionResponse:

        result = validate_customer_session(token)

        if not result["succeed"]:
            raise ValueError(result["message"])

        user = result["data"]

        return CustomerSessionResponse(
            user_id=user["user_id"],
            role_id=user["role_id"],
            role_name=user["role_name"],
            first_name=user["first_name"],
            last_name=user["last_name"],
            email=user["email"],
            phone=user["phone"]
        )
    
# bcrypt helpers for password-based accounts; unrelated to MSG91 widget OTP.

import bcrypt


# Encode the plaintext password as UTF-8 bytes, generate a bcrypt salt, hash the password
# and decode the resulting hash to a string suitable for storage. Currently used by tests,
# not a live registration resolver.
def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    hashed = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    )

    return hashed.decode("utf-8")


# Encode both submitted password and stored hash as bytes and return bcrypt.checkpw
# boolean. authenticate_admin uses this to compare credentials without decrypting a
# password.
def verify_password(password: str, password_hash: str) -> bool:
    password_bytes = password.encode("utf-8")
    hash_bytes = password_hash.encode("utf-8")

    return bcrypt.checkpw(
        password_bytes,
        hash_bytes
    )
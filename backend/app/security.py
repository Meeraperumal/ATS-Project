import hashlib
import hmac
import os
from datetime import timedelta

from jose import JWTError, jwt

from app.config import settings
from app.timeutil import utcnow


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split(":")
    except ValueError:
        return False
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 120_000
    )
    return hmac.compare_digest(digest.hex(), digest_hex)


def create_access_token(recruiter_id: str) -> str:
    payload = {"sub": recruiter_id, "exp": utcnow() + timedelta(hours=12)}
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def recruiter_id_from_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        return payload.get("sub")
    except JWTError:
        return None

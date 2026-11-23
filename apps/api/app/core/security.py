import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from email_validator import EmailNotValidError, validate_email

from app.core.errors import AppError

_hasher = PasswordHasher()
_PASSWORD = re.compile(r"^(?=.*[A-Za-z])(?=.*\d).{12,}$")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def normalize_email(value: str) -> str:
    candidate = value.strip()
    try:
        parsed = validate_email(candidate, check_deliverability=False, globally_deliverable=False)
    except EmailNotValidError as exc:
        lowered = candidate.lower()
        local, separator, domain = lowered.partition("@")
        private_domain = domain.endswith(".home.arpa") or domain.endswith(".local")
        if not separator or not local or not private_domain or any(character.isspace() for character in lowered):
            raise AppError("validation_error", "Enter a valid email address.", 422) from exc
        return lowered
    return parsed.normalized.lower()


def validate_password(value: str) -> str:
    if not _PASSWORD.match(value or ""):
        raise AppError(
            "validation_error",
            "Password must be at least 12 characters and include a letter and a number.",
            422,
        )
    return value


def hash_password(value: str) -> str:
    return _hasher.hash(validate_password(value))


def verify_password(value: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, value)
    except VerifyMismatchError:
        return False


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def expiry(days: int = 0, minutes: int = 0) -> datetime:
    return utcnow() + timedelta(days=days, minutes=minutes)

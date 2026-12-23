from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from app.config import settings

TOKEN_LIFETIME = timedelta(days=7)
TOKEN_ALGORITHM = "HS256"

# This uses Argon2.
password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def check_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password, password_hash)
    except UnknownHashError:
        # The saved value isn't a hash, so no password matches it.
        return False


def create_token(user_id: int) -> str:
    """Create a login token. It contains only the user's id and the expiry time."""
    # The subject of a token has to be a text.
    claims = {"sub": str(user_id), "exp": datetime.now(UTC) + TOKEN_LIFETIME}
    return jwt.encode(claims, settings.jwt_secret, algorithm=TOKEN_ALGORITHM)

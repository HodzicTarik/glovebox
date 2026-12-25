import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_session
from app.models import User, Vehicle
from app.schemas import Id

TOKEN_LIFETIME = timedelta(days=7)
TOKEN_ALGORITHM = "HS256"

# This uses Argon2.
password_hasher = PasswordHash.recommended()

# Answers 401 by itself if the header with the token is missing.
bearer_scheme = HTTPBearer()
# The same for the key of n8n. It has its own header, so it can't be confused
# with a login token.
n8n_key_scheme = APIKeyHeader(name="X-API-Key")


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


def read_token(token: str) -> int:
    """Return the user's id. Raises InvalidTokenError if the token isn't valid."""
    claims = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[TOKEN_ALGORITHM],
        options={"require": ["sub", "exp"]},
    )
    return int(claims["sub"])


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    session: Annotated[Session, Depends(get_session)],
) -> User:
    # The same answer as the one for a missing token.
    not_authenticated = HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = read_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise not_authenticated from None
    user = session.get(User, user_id)
    if user is None:
        raise not_authenticated
    return user


# A route with a parameter of this type needs a login.
CurrentUser = Annotated[User, Depends(get_current_user)]


def get_own_vehicle(
    vehicle_id: Id,
    user: CurrentUser,
    session: Annotated[Session, Depends(get_session)],
) -> Vehicle:
    vehicle = session.scalar(
        select(Vehicle).where(Vehicle.id == vehicle_id, Vehicle.user_id == user.id)
    )
    if vehicle is None:
        # The same answer for someone else's vehicle, so nobody learns that it
        # exists.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vehicle not found")
    return vehicle


# A route with a parameter of this type needs a login and a vehicle_id in its
# address. The vehicle always belongs to the logged-in user.
OwnVehicle = Annotated[Vehicle, Depends(get_own_vehicle)]


def check_n8n_key(key: Annotated[str, Depends(n8n_key_scheme)]) -> None:
    """Refuse everyone except n8n. If no key is set, refuse n8n too."""
    expected = settings.n8n_api_key
    # This takes the same time for every wrong key, so nobody can guess it
    # character by character.
    is_right = secrets.compare_digest(key.encode(), expected.encode())
    if not expected or not is_right:
        raise n8n_key_scheme.make_not_authenticated_error()

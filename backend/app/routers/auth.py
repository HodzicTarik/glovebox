from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import CurrentUser, check_password, create_token, hash_password
from app.database import get_session
from app.models import User
from app.schemas import LoginInput, RegisterInput, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "The email is already registered"}},
)
def register(
    data: RegisterInput, session: Annotated[Session, Depends(get_session)]
) -> TokenResponse:
    user = User(email=data.email, password_hash=hash_password(data.password))
    session.add(user)
    try:
        # The database checks that the email is unique. A check before saving
        # would miss a second request that comes at the same time.
        session.commit()
    except IntegrityError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "This email is already registered"
        ) from None
    return TokenResponse(access_token=create_token(user.id))


@router.post(
    "/login", responses={401: {"description": "The email or the password is wrong"}}
)
def login(
    data: LoginInput, session: Annotated[Session, Depends(get_session)]
) -> TokenResponse:
    user = session.scalar(select(User).where(User.email == data.email))
    if user is None or not check_password(data.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    return TokenResponse(access_token=create_token(user.id))


@router.get("/me", responses={401: {"description": "Not logged in"}})
def get_me(user: CurrentUser) -> UserResponse:
    return UserResponse(email=user.email)

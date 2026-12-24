from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field

# EmailStr also removes spaces around the address.
Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[str, Field(min_length=8, max_length=128)]
# A password that is too short is just a wrong password. The maximum stays,
# because hashing a huge text would slow down the server.
EnteredPassword = Annotated[str, Field(max_length=128)]


class RegisterInput(BaseModel):
    email: Email
    password: NewPassword


class LoginInput(BaseModel):
    email: Email
    password: EnteredPassword


class TokenResponse(BaseModel):
    access_token: str


class UserResponse(BaseModel):
    email: str

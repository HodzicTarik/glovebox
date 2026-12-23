from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field

# EmailStr also removes spaces around the address.
Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[str, Field(min_length=8, max_length=128)]


class RegisterInput(BaseModel):
    email: Email
    password: NewPassword


class TokenResponse(BaseModel):
    access_token: str

from datetime import date
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
)

from app import dates
from app.models import FUEL_TYPES

# EmailStr also removes spaces around the address.
Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[str, Field(min_length=8, max_length=128)]
# A password that is too short is just a wrong password. The maximum stays,
# because hashing a huge text would slow down the server.
EnteredPassword = Annotated[str, Field(max_length=128)]


def refuse_null_character(text: str) -> str:
    """PostgreSQL can't save this character."""
    if "\0" in text:
        raise ValueError("The text can't contain the null character")
    return text


# Spaces around a text are removed before its length is checked.
Text = Annotated[
    str, StringConstraints(strip_whitespace=True), AfterValidator(refuse_null_character)
]
ShortText = Annotated[Text, Field(min_length=1, max_length=100)]
LicensePlate = Annotated[Text, Field(min_length=1, max_length=20)]

# The largest number that fits into an integer column.
Id = Annotated[int, Field(ge=1, le=2_147_483_647)]


def refuse_future_date(day: date) -> date:
    if day > dates.today():
        raise ValueError("The date can't be in the future")
    return day


# The date and the mileage of a mileage entry or a service.
EntryDate = Annotated[date, AfterValidator(refuse_future_date)]
Mileage = Annotated[int, Field(ge=0, le=9_999_999)]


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


class VehicleInput(BaseModel):
    make: ShortText
    model: ShortText
    year: Annotated[int, Field(ge=1900, le=2100)]
    fuel_type: Literal[*FUEL_TYPES]
    license_plate: LicensePlate


class LastEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date: date
    mileage: int


class VehicleMileageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    last_entry: LastEntryResponse | None
    # Empty if it can't be calculated.
    today: int | None
    is_estimated: bool


class VehicleResponse(BaseModel):
    id: int
    make: str
    model: str
    year: int
    fuel_type: str
    license_plate: str
    mileage: VehicleMileageResponse


class MileageInput(BaseModel):
    date: EntryDate
    mileage: Mileage


class MileageResponse(BaseModel):
    id: int
    date: date
    mileage: int

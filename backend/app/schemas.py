from datetime import date
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
    model_validator,
)

from app import dates
from app.models import FUEL_TYPES, ITEM_KINDS, MANUAL_LANGUAGES, REMINDER_STAGES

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
# An empty note, or one with only spaces, counts as no note.
Note = Annotated[
    Text, Field(max_length=2_000), AfterValidator(lambda text: text or None)
]

# The largest number that fits into an integer column.
MAX_INTEGER = 2_147_483_647
Id = Annotated[int, Field(ge=1, le=MAX_INTEGER)]


def refuse_future_date(day: date) -> date:
    if day > dates.today():
        raise ValueError("The date can't be in the future")
    return day


# The date and the mileage of a mileage entry or a service.
EntryDate = Annotated[date, AfterValidator(refuse_future_date)]
Mileage = Annotated[int, Field(ge=0, le=9_999_999)]

# In EUR, up to 99,999,999.99.
Price = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]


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


class ItemInput(BaseModel):
    name: ShortText
    # The check below needs the kind, so it comes before the other fields.
    kind: Literal[*ITEM_KINDS]
    interval_km: Annotated[int, Field(ge=1, le=1_000_000)] | None = None
    interval_months: Annotated[int, Field(ge=1, le=600)] | None = None
    expiry_date: date | None = None
    last_price: Price | None = None

    @field_validator("interval_km", "interval_months", "expiry_date", "last_price")
    @classmethod
    def refuse_fields_of_the_other_kind(cls, value, info: ValidationInfo):
        # The kind is missing here if it is invalid itself.
        kind = info.data.get("kind")
        is_interval = info.field_name in ("interval_km", "interval_months")
        if value is None or kind is None or is_interval == (kind == "regular"):
            return value
        raise ValueError(f"An item of the kind '{kind}' can't have this field")


class ItemResponse(BaseModel):
    id: int
    name: str
    kind: str
    interval_km: int | None
    interval_months: int | None
    expiry_date: date | None
    last_price: Decimal | None
    # Everything below is calculated. A field is empty if there is nothing to
    # calculate it from.
    status: Literal["none", "overdue", "due_soon", "unknown", "ok"]
    is_estimated: bool
    last_done_on: date | None
    last_done_mileage: int | None
    due_date: date | None
    due_mileage: int | None
    days_left: int | None
    km_left: int | None


class ServiceInput(BaseModel):
    date: EntryDate
    mileage: Mileage
    price: Price | None = None
    note: Note | None = None
    # A set, so an id that is sent twice counts once.
    item_ids: set[Id] = set()

    @model_validator(mode="after")
    def refuse_without_item_and_note(self) -> Self:
        if not self.item_ids and self.note is None:
            raise ValueError("A service needs at least one item or a note")
        return self


class ServiceItemResponse(BaseModel):
    id: int
    name: str
    is_deleted: bool


class ServiceResponse(BaseModel):
    id: int
    date: date
    mileage: int
    price: Decimal | None
    note: str | None
    items: list[ServiceItemResponse]


ManualLanguage = Literal[*MANUAL_LANGUAGES]


class ManualResponse(BaseModel):
    file_name: str
    language: str
    page_count: int
    # Pages with a vector, and pages without text, which need none.
    ready_page_count: int
    is_preparing: bool


class QuestionInput(BaseModel):
    question: Annotated[Text, Field(min_length=1, max_length=500)]


class ExcerptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    page_number: int
    excerpt: str


class AnswerResponse(BaseModel):
    # Empty if the manual has no answer.
    answer: str | None
    excerpts: list[ExcerptResponse]


class Reminder(BaseModel):
    """What an email says about one item. n8n sends it back once it was sent."""

    item_id: Id
    stage: Literal[*REMINDER_STAGES]
    due_date: date | None
    due_mileage: Annotated[int, Field(ge=0, le=MAX_INTEGER)] | None

    @model_validator(mode="after")
    def refuse_without_due_value(self) -> Self:
        if self.due_date is None and self.due_mileage is None:
            raise ValueError("A reminder needs a due date or a due mileage")
        return self


class ReminderEmailResponse(BaseModel):
    to: str
    subject: str
    text: str
    html: str
    reminders: list[Reminder]


class SentRemindersInput(BaseModel):
    reminders: list[Reminder]


class MileageRequestEmailResponse(BaseModel):
    to: str
    subject: str
    text: str
    html: str
    vehicle_ids: list[int]


class SentMileageRequestsInput(BaseModel):
    vehicle_ids: list[Id]

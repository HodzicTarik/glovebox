from datetime import date
from typing import Annotated

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Identity,
    MetaData,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

FUEL_TYPES = ("petrol", "diesel", "hybrid", "electric", "lpg", "cng", "other")

IntegerId = Annotated[int, mapped_column(Identity(always=True), primary_key=True)]


class Base(DeclarativeBase):
    # Every constraint gets a name, so a migration can remove it again and
    # Alembic can compare it.
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
        }
    )
    type_annotation_map = {str: Text}


def one_of(column: str, values: tuple[str, ...]) -> str:
    """Return the SQL condition that a column has one of these values."""
    return f"{column} IN ({', '.join(repr(value) for value in values)})"


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("email = lower(email)", name="email_lowercase"),)

    id: Mapped[IntegerId]
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]


class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = (
        CheckConstraint("year BETWEEN 1900 AND 2100", name="year_range"),
        CheckConstraint(one_of("fuel_type", FUEL_TYPES), name="fuel_type_known"),
    )

    id: Mapped[IntegerId]
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    make: Mapped[str]
    model: Mapped[str]
    year: Mapped[int]
    fuel_type: Mapped[str]
    license_plate: Mapped[str]
    # The date of the last monthly email that asked for the mileage.
    mileage_requested_on: Mapped[date | None]


class OdometerReading(Base):
    """A mileage the owner entered. The mileage of a service is in the service."""

    __tablename__ = "odometer_readings"
    __table_args__ = (
        UniqueConstraint("vehicle_id", "reading_date"),
        CheckConstraint("mileage >= 0", name="mileage_not_negative"),
    )

    id: Mapped[IntegerId]
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="CASCADE")
    )
    reading_date: Mapped[date]
    mileage: Mapped[int]

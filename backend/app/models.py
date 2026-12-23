from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    MetaData,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

FUEL_TYPES = ("petrol", "diesel", "hybrid", "electric", "lpg", "cng", "other")
ITEM_KINDS = ("regular", "expiry")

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
    type_annotation_map = {
        str: Text,
        datetime: DateTime(timezone=True),
        # Every decimal number is a price in EUR.
        Decimal: Numeric(10, 2),
    }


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


class MaintenanceItem(Base):
    """Something that has to be done or renewed.

    A regular item can have intervals. An expiry item, such as registration or
    insurance, has an expiry date and the price that was paid last time.
    """

    __tablename__ = "maintenance_items"
    __table_args__ = (
        CheckConstraint(one_of("kind", ITEM_KINDS), name="kind_known"),
        CheckConstraint("interval_km > 0", name="interval_km_positive"),
        CheckConstraint("interval_months > 0", name="interval_months_positive"),
        CheckConstraint("last_price >= 0", name="last_price_not_negative"),
        CheckConstraint(
            "(kind = 'regular' OR (interval_km IS NULL AND interval_months IS NULL))"
            " AND (kind = 'expiry' OR (expiry_date IS NULL AND last_price IS NULL))",
            name="fields_match_kind",
        ),
        # The name of a deleted item can be used again.
        Index(
            "uq_maintenance_items_current_name",
            "vehicle_id",
            text("lower(name)"),
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    id: Mapped[IntegerId]
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str]
    kind: Mapped[str]
    interval_km: Mapped[int | None]
    interval_months: Mapped[int | None]
    expiry_date: Mapped[date | None]
    last_price: Mapped[Decimal | None]
    # Set when the owner deletes the item. The row stays for past services.
    deleted_at: Mapped[datetime | None]


class Service(Base):
    __tablename__ = "services"
    __table_args__ = (
        CheckConstraint("mileage >= 0", name="mileage_not_negative"),
        CheckConstraint("price >= 0", name="price_not_negative"),
        Index(None, "vehicle_id", "service_date"),
    )

    id: Mapped[IntegerId]
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="CASCADE")
    )
    service_date: Mapped[date]
    mileage: Mapped[int]
    price: Mapped[Decimal | None]
    note: Mapped[str | None]


class ServiceItem(Base):
    """An item that was done in a service."""

    __tablename__ = "service_items"

    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"), primary_key=True
    )
    # The app only sets deleted_at on an item. This cascade is for deleting a
    # whole vehicle.
    maintenance_item_id: Mapped[int] = mapped_column(
        ForeignKey("maintenance_items.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )

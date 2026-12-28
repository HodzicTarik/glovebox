from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pgvector.sqlalchemy import VECTOR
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
    func,
    text,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

FUEL_TYPES = ("petrol", "diesel", "hybrid", "electric", "lpg", "cng", "other")
ITEM_KINDS = ("regular", "expiry")
REMINDER_STAGES = ("due_soon", "overdue")

# The languages of a manual, each with the PostgreSQL configuration that knows
# other forms of its words. "bs" stands for Bosnian, Croatian and Serbian.
MANUAL_LANGUAGES = {"en": "english", "bs": "serbian", "de": "german"}
EMBEDDING_DIMENSIONS = 768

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


class SentReminder(Base):
    """An email that was sent about one item, so it is not sent again.

    The stage is what the email said. It is not the status of the item, which is
    always calculated.
    """

    __tablename__ = "sent_reminders"
    __table_args__ = (
        CheckConstraint(one_of("stage", REMINDER_STAGES), name="stage_known"),
        CheckConstraint(
            "due_date IS NOT NULL OR due_mileage IS NOT NULL", name="due_filled"
        ),
        # Without NULLS NOT DISTINCT, a reminder without a due mileage could be
        # saved twice. The automatic name would be too long for PostgreSQL.
        UniqueConstraint(
            "maintenance_item_id",
            "stage",
            "due_date",
            "due_mileage",
            name="uq_sent_reminders_once",
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[IntegerId]
    maintenance_item_id: Mapped[int] = mapped_column(
        ForeignKey("maintenance_items.id", ondelete="CASCADE")
    )
    stage: Mapped[str]
    due_date: Mapped[date | None]
    due_mileage: Mapped[int | None]
    sent_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Manual(Base):
    __tablename__ = "manuals"
    __table_args__ = (
        CheckConstraint("language ~ '^[a-z]{2}$'", name="language_code"),
    )

    id: Mapped[IntegerId]
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="CASCADE"), unique=True
    )
    file_name: Mapped[str]
    # A two-letter code from MANUAL_LANGUAGES.
    language: Mapped[str]
    uploaded_at: Mapped[datetime] = mapped_column(server_default=func.now())


class ManualPage(Base):
    __tablename__ = "manual_pages"
    __table_args__ = (CheckConstraint("page_number >= 1", name="page_number_positive"),)

    manual_id: Mapped[int] = mapped_column(
        ForeignKey("manuals.id", ondelete="CASCADE"), primary_key=True
    )
    page_number: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str]
    # Filled with to_tsvector when the page is saved. PostgreSQL can't do it by
    # itself, because the language is in the manual.
    search_vector: Mapped[str] = mapped_column(TSVECTOR)
    # What the page is about, as numbers. Empty until n8n has returned them.
    embedding: Mapped[list[float] | None] = mapped_column(VECTOR(EMBEDDING_DIMENSIONS))

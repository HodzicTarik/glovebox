"""users, vehicles and odometer readings"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
        sa.CheckConstraint(
            "email = lower(email)", name=op.f("ck_users_email_lowercase")
        ),
    )

    op.create_table(
        "vehicles",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("make", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("fuel_type", sa.Text(), nullable=False),
        sa.Column("license_plate", sa.Text(), nullable=False),
        sa.Column("mileage_requested_on", sa.Date(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vehicles")),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_vehicles_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "year BETWEEN 1900 AND 2100", name=op.f("ck_vehicles_year_range")
        ),
        sa.CheckConstraint(
            "fuel_type IN "
            "('petrol', 'diesel', 'hybrid', 'electric', 'lpg', 'cng', 'other')",
            name=op.f("ck_vehicles_fuel_type_known"),
        ),
    )
    op.create_index(op.f("ix_vehicles_user_id"), "vehicles", ["user_id"])

    op.create_table(
        "odometer_readings",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("reading_date", sa.Date(), nullable=False),
        sa.Column("mileage", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_odometer_readings")),
        sa.ForeignKeyConstraint(
            ["vehicle_id"],
            ["vehicles.id"],
            name=op.f("fk_odometer_readings_vehicle_id_vehicles"),
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint(
            "vehicle_id",
            "reading_date",
            name=op.f("uq_odometer_readings_vehicle_id_reading_date"),
        ),
        sa.CheckConstraint(
            "mileage >= 0", name=op.f("ck_odometer_readings_mileage_not_negative")
        ),
    )


def downgrade() -> None:
    op.drop_table("odometer_readings")
    op.drop_table("vehicles")
    op.drop_table("users")

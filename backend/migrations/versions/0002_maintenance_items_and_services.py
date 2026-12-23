"""maintenance items and services"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "maintenance_items",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("interval_km", sa.Integer(), nullable=True),
        sa.Column("interval_months", sa.Integer(), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("last_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_maintenance_items")),
        sa.ForeignKeyConstraint(
            ["vehicle_id"],
            ["vehicles.id"],
            name=op.f("fk_maintenance_items_vehicle_id_vehicles"),
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "kind IN ('regular', 'expiry')",
            name=op.f("ck_maintenance_items_kind_known"),
        ),
        sa.CheckConstraint(
            "interval_km > 0", name=op.f("ck_maintenance_items_interval_km_positive")
        ),
        sa.CheckConstraint(
            "interval_months > 0",
            name=op.f("ck_maintenance_items_interval_months_positive"),
        ),
        sa.CheckConstraint(
            "last_price >= 0",
            name=op.f("ck_maintenance_items_last_price_not_negative"),
        ),
        sa.CheckConstraint(
            "(kind = 'regular' OR (interval_km IS NULL AND interval_months IS NULL))"
            " AND (kind = 'expiry' OR (expiry_date IS NULL AND last_price IS NULL))",
            name=op.f("ck_maintenance_items_fields_match_kind"),
        ),
    )
    op.create_index(
        op.f("ix_maintenance_items_vehicle_id"), "maintenance_items", ["vehicle_id"]
    )
    op.create_index(
        "uq_maintenance_items_current_name",
        "maintenance_items",
        ["vehicle_id", sa.text("lower(name)")],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "services",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("service_date", sa.Date(), nullable=False),
        sa.Column("mileage", sa.Integer(), nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_services")),
        sa.ForeignKeyConstraint(
            ["vehicle_id"],
            ["vehicles.id"],
            name=op.f("fk_services_vehicle_id_vehicles"),
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "mileage >= 0", name=op.f("ck_services_mileage_not_negative")
        ),
        sa.CheckConstraint("price >= 0", name=op.f("ck_services_price_not_negative")),
    )
    op.create_index(
        op.f("ix_services_vehicle_id_service_date"),
        "services",
        ["vehicle_id", "service_date"],
    )

    op.create_table(
        "service_items",
        sa.Column("service_id", sa.Integer(), nullable=False),
        sa.Column("maintenance_item_id", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint(
            "service_id", "maintenance_item_id", name=op.f("pk_service_items")
        ),
        sa.ForeignKeyConstraint(
            ["service_id"],
            ["services.id"],
            name=op.f("fk_service_items_service_id_services"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["maintenance_item_id"],
            ["maintenance_items.id"],
            name=op.f("fk_service_items_maintenance_item_id_maintenance_items"),
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        op.f("ix_service_items_maintenance_item_id"),
        "service_items",
        ["maintenance_item_id"],
    )


def downgrade() -> None:
    op.drop_table("service_items")
    op.drop_table("services")
    op.drop_table("maintenance_items")

"""sent reminders and manuals"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sent_reminders",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("maintenance_item_id", sa.Integer(), nullable=False),
        sa.Column("stage", sa.Text(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("due_mileage", sa.Integer(), nullable=True),
        sa.Column(
            "sent_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sent_reminders")),
        sa.ForeignKeyConstraint(
            ["maintenance_item_id"],
            ["maintenance_items.id"],
            name=op.f("fk_sent_reminders_maintenance_item_id_maintenance_items"),
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint(
            "maintenance_item_id",
            "stage",
            "due_date",
            "due_mileage",
            name=op.f("uq_sent_reminders_once"),
            postgresql_nulls_not_distinct=True,
        ),
        sa.CheckConstraint(
            "stage IN ('due_soon', 'overdue')",
            name=op.f("ck_sent_reminders_stage_known"),
        ),
        sa.CheckConstraint(
            "due_date IS NOT NULL OR due_mileage IS NOT NULL",
            name=op.f("ck_sent_reminders_due_filled"),
        ),
    )

    op.create_table(
        "manuals",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("file_name", sa.Text(), nullable=False),
        sa.Column("language", sa.Text(), nullable=False),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_manuals")),
        sa.ForeignKeyConstraint(
            ["vehicle_id"],
            ["vehicles.id"],
            name=op.f("fk_manuals_vehicle_id_vehicles"),
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("vehicle_id", name=op.f("uq_manuals_vehicle_id")),
        sa.CheckConstraint(
            "language ~ '^[a-z]{2}$'", name=op.f("ck_manuals_language_code")
        ),
    )

    op.create_table(
        "manual_pages",
        sa.Column("manual_id", sa.Integer(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("search_vector", postgresql.TSVECTOR(), nullable=False),
        sa.PrimaryKeyConstraint(
            "manual_id", "page_number", name=op.f("pk_manual_pages")
        ),
        sa.ForeignKeyConstraint(
            ["manual_id"],
            ["manuals.id"],
            name=op.f("fk_manual_pages_manual_id_manuals"),
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "page_number >= 1", name=op.f("ck_manual_pages_page_number_positive")
        ),
    )


def downgrade() -> None:
    op.drop_table("manual_pages")
    op.drop_table("manuals")
    op.drop_table("sent_reminders")

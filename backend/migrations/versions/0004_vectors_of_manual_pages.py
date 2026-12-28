"""vectors of manual pages"""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import VECTOR

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Turning on an extension can need more rights than the app has. With IF NOT
    # EXISTS, someone else can do it before.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column("manual_pages", sa.Column("embedding", VECTOR(768), nullable=True))


def downgrade() -> None:
    op.drop_column("manual_pages", "embedding")
    op.execute("DROP EXTENSION vector")

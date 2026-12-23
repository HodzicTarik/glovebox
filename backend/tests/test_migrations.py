from alembic import command
from sqlalchemy import inspect

from app.database import engine
from app.models import Base


def table_names() -> set[str]:
    return set(inspect(engine).get_table_names())


def test_migrations_run_up_down_and_up_again(migrated_database, alembic_config):
    all_tables = set(Base.metadata.tables) | {"alembic_version"}
    assert table_names() == all_tables

    command.downgrade(alembic_config, "base")
    assert table_names() == {"alembic_version"}

    command.upgrade(alembic_config, "head")
    assert table_names() == all_tables


def test_models_match_the_migrations(migrated_database, alembic_config):
    # Raises an error that lists the differences, if there are any.
    command.check(alembic_config)

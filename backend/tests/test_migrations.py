from alembic import command
from sqlalchemy import inspect, text

from app.database import engine
from app.models import Base, ManualPage

PAGES = ManualPage.__tablename__


def table_names() -> set[str]:
    return set(inspect(engine).get_table_names())


def test_migrations_run_up_down_and_up_again(migrated_database, alembic_config):
    all_tables = set(Base.metadata.tables) | {"alembic_version"}
    assert table_names() == all_tables

    command.downgrade(alembic_config, "base")
    assert table_names() == {"alembic_version"}

    command.upgrade(alembic_config, "head")
    assert table_names() == all_tables


def test_going_back_removes_the_vectors(migrated_database, alembic_config):
    def vector_parts() -> tuple[bool, bool]:
        """Return if the column and the extension exist."""
        columns = {column["name"] for column in inspect(engine).get_columns(PAGES)}
        with engine.connect() as connection:
            extensions = connection.scalars(text("SELECT extname FROM pg_extension"))
            return "embedding" in columns, "vector" in extensions.all()

    assert vector_parts() == (True, True)

    command.downgrade(alembic_config, "0003")
    assert vector_parts() == (False, False)

    command.upgrade(alembic_config, "head")
    assert vector_parts() == (True, True)


def test_models_match_the_migrations(migrated_database, alembic_config):
    # Raises an error that lists the differences, if there are any.
    command.check(alembic_config)

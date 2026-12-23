from logging.config import fileConfig

from alembic import context

from app.database import engine
from app.models import Base

# The tests run the migrations too. Without disable_existing_loggers=False this
# would turn off the loggers of the app.
fileConfig(context.config.config_file_name, disable_existing_loggers=False)

with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        # The comparison of CHECK constraints is off by default. It only looks at
        # their names, so a CHECK with changed content is not noticed.
        autogenerate_plugins=[
            "alembic.autogenerate.*",
            "alembic.ext.checkconstraint_byname",
        ],
    )
    with context.begin_transaction():
        context.run_migrations()

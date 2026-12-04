from alembic import context

from app.db import Base, engine


def migrate(connection=None):
    context.configure(connection=connection, url=None if connection else engine.url,
                      target_metadata=Base.metadata, literal_binds=connection is None)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    migrate()
else:
    with engine.connect() as connection:
        migrate(connection)

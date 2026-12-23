from alembic import context
from app.models import Base,engine
from app.modules.career import models
if engine.dialect.name != 'sqlite':
    raise RuntimeError('PostgreSQL migrations are not approved in this release.')
with engine.connect() as connection:
    context.configure(connection=connection,target_metadata=Base.metadata,render_as_batch=True)
    with context.begin_transaction(): context.run_migrations()

"""Explicit read-only readiness probe, separate from liveness."""
from sqlalchemy import inspect
from sqlalchemy.exc import SQLAlchemyError
from fastapi import APIRouter, Response
from .models import Base, engine
from .modules.career import models as _career_models

router = APIRouter(tags=['health'])

@router.get('/ready')
def ready(response: Response):
    response.headers['Cache-Control'] = 'no-store'
    try:
        with engine.connect() as connection:
            inspector = inspect(connection)
            tables = set(inspector.get_table_names())
            for table in Base.metadata.sorted_tables:
                if table.name not in tables or not {c.name for c in table.columns}.issubset({c['name'] for c in inspector.get_columns(table.name)}):
                    response.status_code = 503
                    return {'status': 'not_ready', 'reason': 'schema_pending'}
    except SQLAlchemyError:
        response.status_code = 503
        return {'status': 'not_ready', 'reason': 'database_unavailable'}
    return {'status': 'ready'}

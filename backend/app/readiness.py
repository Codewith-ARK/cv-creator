"""Explicit read-only readiness probe, separate from liveness."""
import logging
from sqlalchemy import inspect
from sqlalchemy.exc import SQLAlchemyError
from fastapi import APIRouter, Response, Request
from .diagnostics import log_event, request_id, safe_error
from .models import Base, engine
from .modules.career import models as _career_models

router = APIRouter(tags=['health'])

@router.get('/ready')
def ready(response: Response, request: Request):
    response.headers['Cache-Control'] = 'no-store'
    try:
        with engine.connect() as connection:
            inspector = inspect(connection)
            tables = set(inspector.get_table_names())
            for table in Base.metadata.sorted_tables:
                if table.name not in tables or not {c.name for c in table.columns}.issubset({c['name'] for c in inspector.get_columns(table.name)}):
                    response.status_code = 503
                    log_event('schema_pending', logging.WARNING, request_id=request_id(request), table=table.name)
                    return {'status': 'not_ready', 'reason': 'schema_pending'}
    except SQLAlchemyError as exc:
        log_event('readiness_database_error', logging.ERROR, request_id=request_id(request), **safe_error(exc))
        response.status_code = 503
        return {'status': 'not_ready', 'reason': 'database_unavailable'}
    return {'status': 'ready'}

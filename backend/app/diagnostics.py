"""Privacy-safe logs. Never emit headers, tokens, SQL, request bodies or exception text."""
import json
import logging
import os
import time
import traceback
from pathlib import Path
from uuid import uuid4
from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger('capsule')
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter('%(message)s'))
    logger.addHandler(handler)
logger.propagate = False


def log_event(event, level=logging.INFO, **fields):
    logger.log(level, json.dumps({'service': 'capsule-api', 'event': event, **fields}, separators=(',', ':')))


def safe_error(exc):
    # Frame locations, not exception messages (which may include credentials/PII).
    return {'exception': type(exc).__name__, 'frames': [
        {'file': Path(f.filename).name, 'line': f.lineno, 'function': f.name}
        for f in traceback.extract_tb(exc.__traceback__)[-8:]]}


def request_id(request):
    return getattr(request.state, 'request_id', 'unavailable')


async def observe(request: Request, call_next):
    request.state.request_id = uuid4().hex
    started = time.monotonic()
    try:
        response = await call_next(request)
    except Exception as exc:
        log_event('unhandled_exception', logging.ERROR, request_id=request_id(request), **safe_error(exc))
        response = JSONResponse(status_code=500, content={'detail': 'Unexpected server error.', 'request_id': request_id(request)})
    response.headers['X-Request-ID'] = request_id(request)
    response.headers['Cache-Control'] = 'no-store'
    route = getattr(request.scope.get('route'), 'path', '<unmatched>')
    log_event('request', logging.ERROR if response.status_code >= 500 else logging.WARNING if response.status_code >= 400 else logging.INFO,
              request_id=request_id(request), method=request.method, route=route, status=response.status_code,
              duration_ms=round((time.monotonic()-started)*1000))
    return response

"""Vercel entrypoint: fail closed with a diagnostic response instead of an import crash."""
import logging
import os
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.diagnostics import log_event, observe, request_id, safe_error
from app.deployment_config import configuration_issues, https_origin


def unavailable(code):
    fallback = FastAPI(title='Capsule API', docs_url=None, redoc_url=None, openapi_url=None)
    fallback.middleware('http')(observe)
    origins = [x.strip() for x in os.getenv('CORS_ORIGINS','').split(',') if https_origin(x.strip())]
    if origins:
        fallback.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=['GET','POST','PUT','PATCH','DELETE'], allow_headers=['Authorization','Content-Type'], expose_headers=['X-Request-ID'])

    @fallback.api_route('/{path:path}', methods=['GET','POST','PUT','PATCH','DELETE','OPTIONS','HEAD'])
    async def blocked(request: Request, path: str):
        return JSONResponse(status_code=503, content={'status':'unavailable','code':code,'request_id':request_id(request)})
    return fallback


issues = configuration_issues(os.environ)
if issues:
    log_event('configuration_invalid', logging.ERROR, variables=issues)
    app = unavailable('CONFIGURATION_INVALID')
else:
    try:
        from app.main import app
        log_event('application_imported')
    except Exception as exc:
        log_event('startup_import_failed', logging.ERROR, **safe_error(exc))
        app = unavailable('STARTUP_FAILED')

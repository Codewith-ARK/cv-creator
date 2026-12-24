"""Pure deployment validation; no DB access and no secret values in errors."""
from urllib.parse import urlsplit
from sqlalchemy.engine import make_url


def https_url(value, *, path_allowed=False):
    try:
        p = urlsplit(value)
        return (p.scheme == 'https' and bool(p.hostname) and not p.username and not p.password
                and (path_allowed or not p.path) and not p.query and not p.fragment
                and '*' not in value and not any(c.isspace() for c in value))
    except (ValueError, TypeError):
        return False


def https_origin(value):
    return https_url(value)


def neon_auth_issues(env):
    issues = []
    base = env.get('NEON_AUTH_BASE_URL', '').rstrip('/')
    keys = env.get('NEON_AUTH_JWKS_URL', '')
    if not https_url(base, path_allowed=True) or not urlsplit(base).path.endswith('/auth'):
        issues.append('NEON_AUTH_BASE_URL')
    if not https_url(keys, path_allowed=True):
        issues.append('NEON_AUTH_JWKS_URL')
    elif 'NEON_AUTH_BASE_URL' not in issues and keys != base + '/.well-known/jwks.json':
        # The official branch JWKS endpoint is under the same auth URL.
        issues.append('NEON_AUTH_JWKS_URL')
    return issues


def configuration_issues(env):
    if env.get('VERCEL') != '1' and env.get('CAPSULE_ENV') != 'production':
        return []
    issues = []
    if env.get('CAPSULE_ENV') != 'production': issues.append('CAPSULE_ENV')
    if env.get('CAPSULE_AUTH_MODE') != 'neon': issues.append('CAPSULE_AUTH_MODE')
    if env.get('CAPSULE_LOCAL_INIT', 'false') != 'false': issues.append('CAPSULE_LOCAL_INIT')
    try:
        url = make_url(env.get('DATABASE_URL', ''))
        if url.get_backend_name() not in ('postgres', 'postgresql') or not url.host or not url.database or not url.username or not url.password:
            raise ValueError()
        if (url.host or '').lower().endswith('.neon.tech') and url.query.get('sslmode') not in ('require', 'verify-ca', 'verify-full'):
            raise ValueError()
    except Exception:
        issues.append('DATABASE_URL')
    origins = {s.strip() for s in env.get('CORS_ORIGINS','').split(',') if s.strip()}
    if not origins or not all(https_origin(x) for x in origins): issues.append('CORS_ORIGINS')
    issues.extend(neon_auth_issues(env))
    return issues

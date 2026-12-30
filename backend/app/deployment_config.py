"""Pure deployment validation; no DB access and no secret values in errors."""
from urllib.parse import parse_qs, urlsplit


def https_url(value, *, path_allowed=False):
    try:
        p = urlsplit(value)
        _ = p.port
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
        # Validate URL shape only; SQLAlchemy parses and connects at runtime.
        raw = env.get('DATABASE_URL', '')
        url = urlsplit(raw)
        if (url.scheme not in ('postgres', 'postgresql', 'postgresql+psycopg')
                or not url.hostname or not url.path.strip('/') or not url.username
                or not url.password or url.fragment or any(c.isspace() for c in raw)):
            raise ValueError()
        _ = url.port  # Reject malformed ports.
        if url.hostname.lower().endswith('.neon.tech'):
            modes = parse_qs(url.query, keep_blank_values=True).get('sslmode', [])
            if len(modes) != 1 or modes[0] not in ('require', 'verify-ca', 'verify-full'):
                raise ValueError()
    except (ValueError, TypeError):
        issues.append('DATABASE_URL')
    origins = {s.strip() for s in env.get('CORS_ORIGINS','').split(',') if s.strip()}
    if not origins or not all(https_origin(x) for x in origins): issues.append('CORS_ORIGINS')
    issues.extend(neon_auth_issues(env))
    return issues

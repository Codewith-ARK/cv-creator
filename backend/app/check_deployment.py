"""Optional dependency-free configuration diagnostic; not a build hook. No connection, no migration."""
import os
from .deployment_config import configuration_issues

if __name__ == '__main__':
    issues = configuration_issues(os.environ)
    if issues:
        print('[capsule] Backend deployment configuration invalid: ' + ', '.join(issues), flush=True)
        raise SystemExit(1)
    print('[capsule] Backend configuration preflight passed (values redacted; database not contacted).', flush=True)

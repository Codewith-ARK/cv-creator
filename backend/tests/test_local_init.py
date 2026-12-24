import os
import unittest
import tempfile
import subprocess
import sys
from pathlib import Path

class LocalInitializationTests(unittest.TestCase):
    def test_opt_in_startup_initializes_only_local_sqlite(self):
        with tempfile.TemporaryDirectory() as d:
            env={**os.environ,'DATABASE_URL':'sqlite:///'+str(Path(d)/'local.db'),'CAPSULE_ENV':'development','CAPSULE_AUTH_MODE':'legacy','CAPSULE_LOCAL_INIT':'true'}
            script="from app.main import app; from fastapi.testclient import TestClient; exec('with TestClient(app) as c:\\n assert c.get(\"/ready\").status_code == 200\\n assert c.post(\"/auth/register\",json={\"email\":\"fresh@example.com\",\"password\":\"password123\"}).status_code == 201')"
            r=subprocess.run([sys.executable,'-c',script],env=env,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)

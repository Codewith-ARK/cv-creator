import unittest, tempfile, sqlite3, subprocess, os, sys
from pathlib import Path
from contextlib import closing

class MigrationTest(unittest.TestCase):
    def test_adopt_existing_v04(self):
        with tempfile.TemporaryDirectory() as directory:
            db=Path(directory)/'legacy.db'
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.executescript('''CREATE TABLE users(id INTEGER PRIMARY KEY,email VARCHAR(254) NOT NULL UNIQUE,password TEXT NOT NULL);
                CREATE TABLE items(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),kind VARCHAR(20) NOT NULL,payload TEXT NOT NULL);
                CREATE INDEX ix_items_user_id ON items(user_id);
                INSERT INTO users VALUES(7,'old@example.com','oldhash');
                INSERT INTO items VALUES(9,7,'blocks','{"title":"Old","category":"Experience","content":"Original"}');
                INSERT INTO items VALUES(10,7,'capsules','{"title":"Role","block_ids":[9]}');''')
            env={**os.environ,'DATABASE_URL':'sqlite:///'+str(db)}
            for _ in range(2):
                r=subprocess.run([sys.executable,'-c','from app.migrate import migrate; migrate()'],env=env,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
            with closing(sqlite3.connect(db)) as conn:
                self.assertEqual(conn.execute('SELECT id,email FROM users').fetchall(),[(7,'old@example.com')]);self.assertEqual(conn.execute('SELECT id FROM items ORDER BY id').fetchall(),[(9,),(10,)])
                self.assertEqual(conn.execute('SELECT version_num FROM alembic_version').fetchone()[0],'0003_external_identity');self.assertEqual(conn.execute('SELECT count(*) FROM career_entries').fetchone()[0],0)
            with closing(sqlite3.connect(str(db)+'.v04-backup')) as backup:
                self.assertEqual(backup.execute('SELECT count(*) FROM items').fetchone()[0],2)

import atexit, os, tempfile, unittest
from pathlib import Path
from fastapi.testclient import TestClient

folder=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+str(Path(folder.name)/'test.db')
os.environ['JWT_SECRET']='test-key-not-for-deployment-1234567890'
from app.main import app
from app.migrate import migrate
from app.models import engine

def cleanup_database():
    # Other test modules share this fixture, so release it after the full run.
    try:
        engine.dispose()
    finally:
        folder.cleanup()

atexit.register(cleanup_database)
migrate()  # isolated temporary SQLite database only

class TestAPI(unittest.TestCase):
    def test_workflow(self):
        with TestClient(app) as c:
            def signup(email):
                r=c.post('/auth/register',json={'email':email,'password':'password123'})
                self.assertEqual(r.status_code,201,r.text)
                return {'Authorization':'Bearer '+r.json()['access_token']}
            a=signup('a@example.com'); b=signup('b@example.com')
            self.assertEqual(c.get('/blocks').status_code,401)
            block=c.post('/blocks',headers=a,json={'title':'Contact','category':'Personal','content':'Email: a@example.com'})
            self.assertEqual(block.status_code,201,block.text); bid=block.json()['id']
            self.assertEqual(c.get('/blocks',headers=b).json(),[])
            self.assertEqual(c.put(f'/blocks/{bid}',headers=b,json={'title':'x','category':'Personal','content':'x'}).status_code,404)
            self.assertEqual(c.post('/capsules',headers=b,json={'title':'Other','block_ids':[bid]}).status_code,404)
            capsule=c.post('/capsules',headers=a,json={'title':'Developer','block_ids':[bid]}); self.assertEqual(capsule.status_code,201,capsule.text)
            resume=c.post('/resumes',headers=a,json={'title':'CV','block_ids':[bid]}); self.assertEqual(resume.status_code,201,resume.text)
            self.assertEqual(c.delete(f'/blocks/{bid}',headers=a).status_code,409)
            self.assertEqual(c.delete('/resumes/'+str(resume.json()['id']),headers=a).status_code,200)
            self.assertEqual(c.delete('/capsules/'+str(capsule.json()['id']),headers=a).status_code,200)
            self.assertEqual(c.delete(f'/blocks/{bid}',headers=a).status_code,200)
            self.assertEqual(c.post('/auth/login',json={'email':'a@example.com','password':'wrongpassword'}).status_code,401)
            self.assertEqual(c.post('/auth/login',json={'email':'a@example.com','password':'password123'}).status_code,200)
if __name__=='__main__': unittest.main()

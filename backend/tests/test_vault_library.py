import unittest
from test_api import app
from fastapi.testclient import TestClient


class VaultLibraryTest(unittest.TestCase):
    def test_owner_scoped_grouped_library(self):
        with TestClient(app) as c:
            def signup(email):
                r = c.post('/auth/register', json={'email':email,'password':'password123'})
                self.assertEqual(r.status_code,201,r.text)
                return {'Authorization':'Bearer '+r.json()['access_token']}
            a=signup('vault-library-a@example.com'); b=signup('vault-library-b@example.com')
            prefix='/api/v1'
            def post(path, data):
                r=c.post(path, headers=a, json=data)
                self.assertEqual(r.status_code,201,r.text)
                return r.json()
            self.assertEqual(c.get(prefix+'/career/library').status_code,401)
            p=c.patch(prefix+'/profile',headers=a,json={'first_name':'Alex','last_name':'Morgan'})
            self.assertEqual(p.status_code,200,p.text)
            post(prefix+'/profile/links',{'label':'Portfolio','url':'https://example.com'})
            group=post(prefix+'/skill-groups',{'name':'Engineering','initial_skills':['Python','React']})
            archived=post(prefix+'/career/educations',{'degree':'BS','institution_name':'Example University'})
            active=post(prefix+'/career/experiences',{'job_title':'Developer','company_name':'Example','start_date':'2025-01','is_current':True})
            self.assertEqual(c.delete(prefix+'/career/educations/'+str(archived['id']),headers=a).status_code,200)
            original=post('/blocks',{'title':'Imported project','category':'Projects','content':'Unstructured text'})
            answer=post('/blocks',{'title':'Why this role?','category':'Answers','content':'My response'})
            converted=post('/blocks',{'title':'Legacy certificate','category':'Certifications','content':'Source text'})
            post(prefix+'/career/certifications',{'name':'Certificate','issuer':'Example','legacy_id':converted['id']})
            r=c.get(prefix+'/career/library',headers=a)
            self.assertEqual(r.status_code,200,r.text)
            library=r.json(); records=library['records']
            self.assertEqual(library['profile']['first_name'],'Alex')
            self.assertIsInstance(library['profile']['block_id'],int)
            self.assertIsInstance(records['experiences'][0]['block_id'],int)
            self.assertIsInstance(records['skill-groups'][0]['block_id'],int)
            assembled=post('/resumes',{'title':'Assembled from Vault','block_ids':[library['profile']['block_id'],records['experiences'][0]['block_id']]})
            self.assertEqual(len(assembled['snapshot']),2)
            self.assertEqual(len(records['links']),1)
            self.assertEqual(records['skill-groups'][0]['id'],group['id'])
            self.assertEqual(len(records['skills']),2)
            self.assertEqual([e['id'] for e in records['experiences']],[active['id']])
            self.assertEqual(records['educations'],[])
            self.assertEqual([e['id'] for e in records['archived']],[archived['id']])
            self.assertEqual([e['id'] for e in records['legacy']],[original['id']])
            self.assertEqual([e['id'] for e in records['answers']],[answer['id']])
            self.assertEqual(records['converted-originals'][0]['content'],'Source text')
            self.assertEqual(len(records['certifications']),1)
            isolated=c.get(prefix+'/career/library',headers=b).json()
            self.assertIsNone(isolated['profile'])
            self.assertTrue(all(not value for value in isolated['records'].values()))
            self.assertEqual(c.post(prefix+'/career/educations/'+str(archived['id'])+'/restore',headers=a).status_code,200)
            refreshed=c.get(prefix+'/career/library',headers=a).json()['records']
            self.assertEqual(refreshed['archived'],[])
            self.assertEqual(refreshed['educations'][0]['id'],archived['id'])

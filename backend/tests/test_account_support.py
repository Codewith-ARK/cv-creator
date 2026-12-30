import unittest
from uuid import uuid4
from fastapi.testclient import TestClient
from test_api import app

class AccountSupportTest(unittest.TestCase):
    def test_export_erase_owner_and_archive(self):
        with TestClient(app) as client:
            def signup():
                r=client.post('/auth/register',json={'email':f'{uuid4().hex}@example.com','password':'password123'})
                self.assertEqual(r.status_code,201,r.text)
                return {'Authorization':'Bearer '+r.json()['access_token']}
            a,b=signup(),signup()
            for h,name in ((a,'Owner A'),(b,'Owner B')):
                r=client.patch('/api/v1/profile',headers=h,json={'first_name':name,'last_name':'Tester','email':'test@example.com'})
                self.assertEqual(r.status_code,200,r.text)
                r=client.post('/api/v1/profile/links',headers=h,json={'label':'Website','url':'https://example.com'})
                self.assertEqual(r.status_code,201,r.text)
                r=client.post('/api/v1/skill-groups',headers=h,json={'name':'Technical','initial_skills':['React']})
                self.assertEqual(r.status_code,201,r.text)
                skill=client.get('/api/v1/skills',headers=h).json()[0]['id']
                r=client.post('/api/v1/career/experiences',headers=h,json={'job_title':'Engineer','company_name':'Example','start_date':'2025-01','is_current':True,'skill_ids':[skill]})
                self.assertEqual(r.status_code,201,r.text)
                self.assertEqual(client.delete('/api/v1/career/experiences/'+str(r.json()['id']),headers=h).status_code,200)
                blocks=client.get('/blocks',headers=h).json()
                r=client.post('/resumes',headers=h,json={'title':name+' resume','block_ids':[x['id'] for x in blocks]})
                self.assertEqual(r.status_code,201,r.text)
            self.assertEqual(client.get('/api/v1/account/export').status_code,401)
            r=client.get('/api/v1/account/export',headers=a)
            self.assertEqual(r.status_code,200,r.text);d=r.json()
            self.assertEqual(d['profile']['first_name'],'Owner A')
            self.assertEqual(len(d['career_entries']),1);self.assertIsNotNone(d['career_entries'][0]['archived_at'])
            self.assertEqual(len(d['profile_links']),1);self.assertEqual(len(d['skills']),1)
            self.assertNotIn('password',d['account']);self.assertNotIn('Owner B',r.text)
            self.assertEqual(client.post('/api/v1/account/erase-workspace',headers=a,json={'confirmation':'wrong'}).status_code,422)
            self.assertEqual(client.post('/api/v1/account/erase-workspace',headers=a,json={'confirmation':'DELETE WORKSPACE DATA'}).status_code,200)
            d=client.get('/api/v1/account/export',headers=a).json()
            self.assertIsNone(d['profile'])
            for key in ['profile_links','career_entries','skill_groups','skills','items','legacy_links']:self.assertEqual(d[key],[],key)
            self.assertEqual(client.get('/api/v1/account/export',headers=b).json()['profile']['first_name'],'Owner B')
            self.assertEqual(len(client.get('/resumes',headers=b).json()),1)
            self.assertEqual(client.get('/auth/me',headers=a).status_code,200)

    def test_feedback_and_deletion_request(self):
        with TestClient(app) as client:
            r=client.post('/auth/register',json={'email':f'{uuid4().hex}@example.com','password':'password123'});self.assertEqual(r.status_code,201)
            h={'Authorization':'Bearer '+r.json()['access_token']}
            self.assertEqual(client.post('/api/v1/account/feedback',json={'category':'bug','message':'x'}).status_code,401)
            self.assertEqual(client.post('/api/v1/account/feedback',headers=h,json={'category':'extension','matched':2,'filled':3}).status_code,422)
            result=client.post('/api/v1/account/feedback',headers=h,json={'category':'extension','platform':'fixture','matched':3,'filled':2,'message':'Safe synthetic test'})
            self.assertEqual(result.status_code,201,result.text)
            one=client.post('/api/v1/account/feedback',headers=h,json={'category':'account_deletion_request'});two=client.post('/api/v1/account/feedback',headers=h,json={'category':'account_deletion_request'})
            self.assertEqual(one.status_code,201);self.assertEqual(one.json(),two.json())
            self.assertEqual(client.get('/blocks',headers=h).json(),[])
            items=client.get('/api/v1/account/export',headers=h).json()['items']
            self.assertEqual([i['kind'] for i in items],['support','support'])
            self.assertEqual(items[0]['payload']['filled'],2)

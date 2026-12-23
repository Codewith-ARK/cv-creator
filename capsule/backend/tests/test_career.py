import unittest
from test_api import app
from fastapi.testclient import TestClient
from app.models import Session, Item
import json

class CareerTest(unittest.TestCase):
    def test_structured_workflow(self):
        with TestClient(app) as c:
            def signup(email):
                r=c.post('/auth/register',json={'email':email,'password':'password123'});self.assertEqual(r.status_code,201,r.text);return {'Authorization':'Bearer '+r.json()['access_token']}
            a=signup('career@example.com');b=signup('other-career@example.com');prefix='/api/v1'
            def post(path,data,status=201,headers=a):
                r=c.post(prefix+path,json=data,headers=headers);self.assertEqual(r.status_code,status,r.text);return r.json()
            group=post('/skill-groups',{'name':'Backend'});skill=post('/skills',{'name':'Python','group_id':group['id']})
            post('/skills',{'name':'Python','group_id':group['id']},404,b)
            base={'job_title':'Developer','company_name':'Example','start_date':'2023-01','is_current':True,'skill_ids':[skill['id']]}
            post('/career/experiences',{**base,'end_date':'2024-01'},422)
            post('/career/experiences',base,404,b)
            legacy=c.post('/blocks',headers=a,json={'title':'Old job','category':'Experience','content':'Original details'}).json();bid=legacy['id']
            capsule=c.post('/capsules',headers=a,json={'title':'Developer','block_ids':[bid]}).json()
            entry=post('/career/experiences',{**base,'legacy_id':bid,'description':'Original details'})
            self.assertEqual(c.get(prefix+'/career/experiences',headers=b).json(),[])
            url=prefix+'/career/experiences/'+str(entry['id'])
            self.assertEqual(c.patch(url,headers=b,json={'job_title':'Stolen'}).status_code,404)
            r=c.patch(url,headers=a,json={'job_title':'Senior Developer'});self.assertEqual(r.status_code,200,r.text)
            block=next(x for x in c.get('/blocks',headers=a).json() if x['id']==bid);self.assertEqual(block['title'],'Senior Developer');self.assertIn('Python',block['content'])
            self.assertEqual(c.get('/capsules',headers=a).json()[0]['block_ids'],[bid])
            self.assertEqual(c.put('/blocks/'+str(bid),headers=a,json={'title':'x','category':'Experience','content':'x'}).status_code,409)
            post('/career/educations',{'institution_name':'University','degree':'BS'})
            post('/career/projects',{'name':'Capsule'})
            post('/career/certifications',{'name':'Certificate','issuer':'Issuer','issue_date':'2024-02','expiration_date':'2023-01'},422)
            post('/career/certifications',{'name':'Certificate','issuer':'Issuer'})
            post('/career/languages',{'name':'English','proficiency':'fluent'})
            r=c.patch(prefix+'/profile',headers=a,json={'first_name':'Alex','last_name':'Morgan','email':'alex@example.com'});self.assertEqual(r.status_code,200,r.text)
            post('/profile/links',{'label':'LinkedIn','url':'https://linkedin.com/in/example'})
            self.assertEqual(c.get(prefix+'/profile',headers=b).json(),None)
            self.assertEqual(c.delete(prefix+'/skills/'+str(skill['id']),headers=a).status_code,409)
            self.assertEqual(c.delete(url,headers=a).status_code,200)
            self.assertEqual(c.get(prefix+'/career/experiences',headers=a).json(),[])
            self.assertTrue(any(x['id']==bid for x in c.get('/blocks',headers=a).json()))
            self.assertEqual(c.get(prefix+'/career/archived',headers=a).json()[0]['id'],entry['id'])
            self.assertEqual(c.post(url+'/restore',headers=b).status_code,404)
            self.assertEqual(c.post(url+'/restore',headers=a).status_code,200)
            self.assertEqual(c.get(prefix+'/career/archived',headers=a).json(),[])
            originals=c.get(prefix+'/career/converted-originals',headers=a).json()
            self.assertEqual(originals[0]['content'],'Original details')
            self.assertEqual(c.get(prefix+'/career/converted-originals',headers=b).json(),[])
            group2=post('/skill-groups',{'name':'Frontend','initial_skills':['React','TypeScript']})
            self.assertEqual(c.patch(prefix+'/skill-groups/'+str(group2['id']),headers=a,json={'name':'Backend'}).status_code,409)
            self.assertEqual(len(c.get(prefix+'/skills',headers=a).json()),3)
            self.assertIn('Experience',c.get('/openapi.json').json()['components']['schemas'])


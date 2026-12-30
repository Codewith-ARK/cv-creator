import json, unittest
from io import BytesIO
from docx import Document
from fastapi.testclient import TestClient
from test_api import app
from app.models import Session, Item

class DocumentsTest(unittest.TestCase):
    def test_snapshots_revision_exports_and_ownership(self):
        with TestClient(app) as c:
            def signup(name):
                r=c.post('/auth/register',json={'email':name+'@example.com','password':'password123'})
                self.assertEqual(r.status_code,201,r.text)
                return {'Authorization':'Bearer '+r.json()['access_token']}
            a=signup('doc-owner');b=signup('doc-other')
            def post(path,data,headers=a):
                r=c.post(path,json=data,headers=headers);self.assertEqual(r.status_code,201,r.text);return r.json()
            def put(path,data,headers=a):return c.put(path,json=data,headers=headers)
            block=post('/blocks',{'title':'Engineer','category':'Experience','content':'Original content'})
            capsule=post('/capsules',{'title':'Role','block_ids':[block['id']],'overrides':[{**block,'content':'Role-specific'}]})
            self.assertEqual(capsule['overrides'][0]['content'],'Role-specific')
            self.assertEqual(c.post('/capsules',headers=b,json={'title':'Invalid','block_ids':[block['id']],'overrides':[block]}).status_code,404)
            self.assertEqual(c.post('/capsules',headers=a,json={'title':'Invalid','block_ids':[],'overrides':[block]}).status_code,422)
            result=put('/capsules/'+str(capsule['id']),{'title':'Renamed','block_ids':[block['id']]})
            self.assertEqual(result.json()['overrides'],capsule['overrides'])
            doc=post('/resumes',{'title':'My CV','block_ids':[block['id']]})
            self.assertEqual(doc['snapshot'],[block]);self.assertEqual(doc['revision'],1)
            rid=doc['id'];url=f'/resumes/{rid}'
            self.assertEqual(put('/blocks/'+str(block['id']),{'title':'Engineer','category':'Experience','content':'Vault changed'}).status_code,200)
            self.assertEqual(c.get('/resumes',headers=a).json()[0]['snapshot'][0]['content'],'Original content')
            result=put(url,{'title':'Tailored','block_ids':[block['id']],'snapshot':[{**block,'content':'Tailored content'}],'revision':1,'template':'compact'})
            self.assertEqual(result.status_code,200,result.text);doc=result.json();self.assertEqual(doc['revision'],2)
            self.assertEqual(put(url,{'title':'Stale','block_ids':[block['id']],'revision':1}).status_code,409)
            self.assertEqual(put(url,{'title':'Other','block_ids':[block['id']],'revision':2},b).status_code,404)
            self.assertEqual(put(url,{'title':'Invalid','block_ids':[block['id']],'snapshot':[],'revision':2}).status_code,422)
            self.assertEqual(c.post('/resumes',headers=b,json={'title':'Other CV','block_ids':[block['id']],'snapshot':[block]}).status_code,404)
            export=f'/api/v1/documents/resumes/{rid}/docx'
            self.assertEqual(c.get(export).status_code,401)
            self.assertEqual(c.get(export,headers=b).status_code,404)
            r=c.get(export,headers=a);self.assertEqual(r.status_code,200,r.text[:200] if r.status_code!=200 else '')
            self.assertIn('Tailored content',[p.text for p in Document(BytesIO(r.content)).paragraphs])
            copy=post('/resumes',{'title':'Copy','block_ids':doc['block_ids'],'snapshot':doc['snapshot'],'template':doc['template']})
            self.assertEqual(copy['snapshot'],doc['snapshot']);self.assertNotEqual(copy['id'],rid)
            refreshed=put(url,{'title':'Refreshed','block_ids':[block['id']],'refresh_sources':True,'revision':2})
            self.assertEqual(refreshed.status_code,200,refreshed.text);self.assertEqual(refreshed.json()['snapshot'][0]['content'],'Vault changed')
            # Simulate an existing pre-snapshot row, then explicitly save it.
            with Session() as db:
                owner=db.get(Item,rid).user_id
                old=Item(kind='resumes',user_id=owner,payload=json.dumps({'title':'Old','block_ids':[block['id']]}));db.add(old);db.commit();oldid=old.id
            self.assertEqual(c.get(f'/api/v1/documents/resumes/{oldid}/docx',headers=a).status_code,409)
            frozen=put(f'/resumes/{oldid}',{'title':'Old','block_ids':[block['id']],'revision':0});self.assertEqual(frozen.status_code,200,frozen.text)
            self.assertEqual(frozen.json()['snapshot'][0]['content'],'Vault changed')
            letter=post('/letters',{'title':'Letter','content':'Hello hiring team'})
            self.assertEqual(c.get('/letters',headers=b).json(),[])
            updated=put('/letters/'+str(letter['id']),{'title':'Letter','content':'Updated text','revision':1});self.assertEqual(updated.status_code,200,updated.text)
            self.assertEqual(put('/letters/'+str(letter['id']),{'title':'Stale','content':'Stale','revision':1}).status_code,409)
            r=c.get('/api/v1/documents/letters/'+str(letter['id'])+'/docx',headers=a);self.assertEqual(r.status_code,200)
            self.assertIn('Updated text',[p.text for p in Document(BytesIO(r.content)).paragraphs])
            self.assertEqual(c.delete('/letters/'+str(letter['id']),headers=b).status_code,404)
            self.assertEqual(c.delete('/letters/'+str(letter['id']),headers=a).status_code,200)

import unittest
from io import BytesIO
from fastapi.testclient import TestClient
from fastapi import HTTPException
from unittest.mock import patch
from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
from test_api import app
from app.modules.documents.presentation import profile_presentation

class CVImportTest(unittest.TestCase):
    def test_review_first_and_atomic_import(self):
        with TestClient(app) as c:
            def signup(name):
                r=c.post('/auth/register',json={'email':name+'@example.com','password':'password123'})
                self.assertEqual(r.status_code,201,r.text)
                return {'Authorization':'Bearer '+r.json()['access_token']}
            a=signup('import-user');b=signup('import-other')
            url='/api/v1/documents/import'
            text=b'Alex Example\nSoftware Developer\nExperience\nBuilt an application\nEducation\nExample University'
            self.assertEqual(c.post(url+'/preview?format=txt',content=text).status_code,401)
            r=c.post(url+'/preview?format=txt',headers=a,content=text);self.assertEqual(r.status_code,200,r.text)
            sections=r.json()['sections'];self.assertEqual([s['category'] for s in sections],['Personal','Experience','Education'])
            self.assertEqual(c.get('/blocks',headers=a).json(),[])
            self.assertEqual(c.post(url+'/commit',headers=a,json={'title':'Import','sections':[{'title':'Bad','category':'Unknown','content':'data'}]}).status_code,422)
            self.assertEqual(c.get('/blocks',headers=a).json(),[])
            with patch('app.modules.documents.import_cv.resume_payload',side_effect=HTTPException(422,'Test rollback')):
                self.assertEqual(c.post(url+'/commit',headers=a,json={'title':'Rollback','sections':sections}).status_code,422)
            self.assertEqual(c.get('/blocks',headers=a).json(),[])
            r=c.post(url+'/commit',headers=a,json={'title':'Reviewed CV','sections':sections});self.assertEqual(r.status_code,201,r.text)
            result=r.json();self.assertEqual(result['revision'],1);self.assertEqual(len(result['snapshot']),3)
            self.assertEqual(len(c.get('/blocks',headers=a).json()),3)
            self.assertEqual(c.get('/resumes',headers=b).json(),[])
            self.assertEqual(c.get('/blocks',headers=b).json(),[])
            self.assertEqual(c.post(url+'/preview?format=txt',headers=a,content=b'x'*(2*1024*1024+1)).status_code,413)
            self.assertEqual(c.post(url+'/preview?format=docx',headers=a,content=b'not docx').status_code,422)
            self.assertEqual(c.post(url+'/preview?format=pdf',headers=a,content=b'not pdf').status_code,422)
            doc=Document();doc.add_heading('Skills');doc.add_paragraph('Python and SQL');table=doc.add_table(rows=1,cols=2);table.cell(0,0).text='React';table.cell(0,1).text='Vite';buf=BytesIO();doc.save(buf)
            r=c.post(url+'/preview?format=docx',headers=a,content=buf.getvalue());self.assertEqual(r.status_code,200,r.text);self.assertIn('React | Vite',r.json()['sections'][0]['content'])
            writer=PdfWriter();page=writer.add_blank_page(width=595,height=842)
            font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
            page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})})
            stream=DecodedStreamObject();stream.set_data(b'BT /F1 12 Tf 50 750 Td (Example CV) Tj ET');page[NameObject('/Contents')]=writer._add_object(stream)
            buf=BytesIO();writer.write(buf);r=c.post(url+'/preview?format=pdf',headers=a,content=buf.getvalue());self.assertEqual(r.status_code,200,r.text);self.assertIn('Example CV',r.json()['sections'][0]['content'])
            writer=PdfWriter();writer.add_blank_page(width=595,height=842);buf=BytesIO();writer.write(buf);self.assertEqual(c.post(url+'/preview?format=pdf',headers=a,content=buf.getvalue()).status_code,422)

    def test_profile_presentation_preserves_snapshot(self):
        block={'title':'Alex Example','category':'Personal','content':'Name: Alex Example\nFirst name: Alex\nLast name: Example\nDeveloper\nEmail: alex@example.invalid\nSummary'}
        contacts,body=profile_presentation(block);self.assertEqual(contacts,['alex@example.invalid']);self.assertEqual(body,'Developer\nSummary');self.assertIn('First name:',block['content'])
        raw={'title':'My contact','category':'Personal','content':'Name: Something\nOther text'};self.assertEqual(profile_presentation(raw),([],raw['content']))

"""Exercise the exact public API payloads used by the three-step onboarding."""
import unittest
from fastapi.testclient import TestClient
from test_api import app


class OnboardingContractTest(unittest.TestCase):
    def test_profile_records_and_first_resume(self):
        with TestClient(app) as client:
            def signup(email):
                result = client.post('/auth/register', json={'email': email, 'password': 'password123'})
                self.assertEqual(result.status_code, 201, result.text)
                return {'Authorization': 'Bearer ' + result.json()['access_token']}
            own = signup('setup-contract@example.com')
            other = signup('setup-contract-other@example.com')
            self.assertIsNone(client.get('/api/v1/profile', headers=own).json())
            result = client.patch('/api/v1/profile', headers=own, json={
                'first_name': 'Alex', 'last_name': 'Morgan', 'headline': 'Engineer',
                'city': 'Karachi', 'country': 'Pakistan'})
            self.assertEqual(result.status_code, 200, result.text)
            result = client.patch('/api/v1/profile', headers=own, json={'summary':'Retained details'})
            self.assertEqual(result.status_code, 200, result.text)
            result = client.patch('/api/v1/profile', headers=own, json={
                'first_name':'Alex', 'last_name':'Morgan', 'headline':'Developer', 'city':'Karachi', 'country':'Pakistan'})
            self.assertEqual(result.json()['summary'], 'Retained details')
            for route, payload in [
                ('/career/educations', {'institution_name':'University', 'degree':'BS'}),
                ('/career/projects', {'name':'Portfolio','short_description':'Web app'}),
                ('/career/experiences', {'job_title':'Engineer','company_name':'Example','start_date':'2025-01','end_date':None,'is_current':True}),
                ('/skill-groups', {'name':'Technical','initial_skills':['React','Python']})]:
                result = client.post('/api/v1' + route, headers=own, json=payload)
                self.assertEqual(result.status_code, 201, result.text)
            blocks = client.get('/blocks', headers=own).json()
            self.assertEqual(len(blocks), 5)
            ids = [block['id'] for block in blocks]
            draft = {'title':'My first resume','block_ids':ids}
            self.assertEqual(client.post('/resumes', headers=other, json=draft).status_code, 404)
            result = client.post('/resumes', headers=own, json=draft)
            self.assertEqual(result.status_code, 201, result.text)
            self.assertEqual(client.get('/resumes', headers=own).json()[0]['block_ids'], ids)
            self.assertEqual(client.get('/resumes', headers=other).json(), [])

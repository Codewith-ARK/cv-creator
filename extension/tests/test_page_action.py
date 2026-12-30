"""Synthetic browser DOM checks, not a loaded-extension or live ATS test.
Optional local tool: Python playwright and Chromium. No requests to job sites.
"""
from pathlib import Path
import os
import unittest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SOURCE = (ROOT.parent / 'static/page-action.js').read_text().replace('export function pageAction','function pageAction')
VALUES = {'firstName':'Alex','lastName':'Morgan','email':'alex@example.test','phone':'+923001234567','website':'https://example.test','city':'Karachi','country':'Pakistan'}

class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        path = os.environ.get('CHROMIUM_EXECUTABLE','/usr/bin/chromium')
        cls.browser = cls.pw.chromium.launch(executable_path=path, headless=True, args=['--no-sandbox'])
    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop()
    def fixture(self,name):
        page=self.browser.new_page()
        # Use a local in-memory HTML document; no web navigation required.
        page.set_content((ROOT/'fixtures'/name).read_text())
        # about:blank in Chromium may lack secure-context randomUUID; fixtures
        # need unique identifiers only. Real HTTPS pages use the browser API.
        page.evaluate("""()=>{if(!crypto.randomUUID){let n=0;Object.defineProperty(crypto,'randomUUID',{value:()=>`fixture-${++n}`})}}""")
        self.addCleanup(page.close)
        return page
    def action(self,page,kind,payload):
        return page.evaluate('([kind,payload])=>{'+SOURCE+'; return pageAction(kind,payload)}',[kind,payload])
    def scan(self,page):
        return self.action(page,'scan',{'id':'fixture-scan','keys':list(VALUES)})['matches']
    def test_basic_fill_and_undo(self):
        page=self.fixture('basic.html');matches=self.scan(page)
        self.assertEqual({m['key'] for m in matches},{'firstName','lastName','email','phone','website'})
        self.assertEqual(page.locator('#email').input_value(),'')
        payload={'id':'fixture-scan','values':{m['id']:VALUES[m['key']] for m in matches}}
        self.assertEqual(self.action(page,'fill',payload)['count'],5)
        self.assertEqual(page.locator('#email').input_value(),'alex@example.test')
        self.assertEqual(page.locator('#existing').input_value(),'Canada')
        self.assertEqual(page.locator('#salary').input_value(),'')
        self.assertFalse(page.evaluate('Boolean(window.submitted)'))
        self.assertGreaterEqual(page.evaluate('window.changes'),5)
        page.locator('#first').fill('User edited')
        self.assertEqual(self.action(page,'undo',{'id':'fixture-scan'})['count'],4)
        self.assertEqual(page.locator('#first').input_value(),'User edited')
        self.assertEqual(page.locator('#email').input_value(),'')
    def test_duplicate_readonly_sensitive_and_validation(self):
        page=self.fixture('ambiguous.html');matches=self.scan(page)
        self.assertEqual({m['key'] for m in matches},{'firstName','phone','website'})
        result=self.action(page,'fill',{'id':'fixture-scan','values':{m['id']:VALUES[m['key']] for m in matches}})
        self.assertEqual(result['count'],1) # maxlength and pattern rejected
        self.assertEqual(page.locator('#firstEmail').input_value(),'')
        self.assertEqual(page.locator('#referenceEmail').input_value(),'')
        self.assertEqual(page.locator('#short').input_value(),'')
        self.assertEqual(page.locator('#portfolio').input_value(),'https://example.test')
    def test_stale_dom_and_navigation(self):
        page=self.fixture('basic.html');matches=self.scan(page)
        page.locator('#first').evaluate("el=>el.name='reference_first_name'")
        page.locator('#email').fill('Already typed')
        result=self.action(page,'fill',{'id':'fixture-scan','values':{m['id']:VALUES[m['key']] for m in matches}})
        self.assertEqual(result['count'],3)
        self.assertEqual(page.locator('#first').input_value(),'')
        self.assertEqual(page.locator('#email').input_value(),'Already typed')
        page.evaluate("location.hash='next-step'")
        self.assertTrue(self.action(page,'undo',{'id':'fixture-scan'})['stale'])

if __name__=='__main__':unittest.main(verbosity=2)

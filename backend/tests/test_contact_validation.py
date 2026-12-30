import importlib.util
import unittest
from pydantic import ValidationError
from app.modules.career.schemas import Profile
from app.modules.career.contact import normalize_phone, phone_regions

HAS_PHONE_LIBRARY = importlib.util.find_spec('phonenumbers') is not None

class ContactValidationTests(unittest.TestCase):
    def test_title_limit_and_email(self):
        base = {'first_name':'Alex','last_name':'Morgan'}
        self.assertEqual(Profile(**base, headline='x'*80, email='alex@example.com').headline, 'x'*80)
        with self.assertRaises(ValidationError):
            Profile(**base, headline='x'*81)
        with self.assertRaises(ValidationError):
            Profile(**base, headline='x'*80+' ')
        with self.assertRaises(ValidationError):
            Profile(**base, email='not-an-email')
        self.assertEqual(Profile(**base, phone='').phone, '')

    @unittest.skipUnless(HAS_PHONE_LIBRARY, 'phonenumbers dependency is not installed')
    def test_phone_validation_and_regions(self):
        self.assertEqual(normalize_phone('+44 20 8366 1177'), '+442083661177')
        self.assertEqual(normalize_phone('+92 300 1234567'), '+923001234567')
        for invalid in ('+92 123', '03001234567', '+1 000 000 0000', 'nonsense'):
            with self.assertRaises(ValueError):
                normalize_phone(invalid)
        self.assertIn({'code':'PK','dial':'+92'}, phone_regions())
        self.assertIn({'code':'US','dial':'+1'}, phone_regions())
        self.assertEqual(normalize_phone(''), '')
        with self.assertRaises(ValidationError):
            Profile(first_name='Alex', last_name='Morgan', phone='+92 1')

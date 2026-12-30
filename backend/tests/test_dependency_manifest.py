"""Keep native deployment and requirements-based installations equivalent."""
from pathlib import Path
import tomllib
import unittest


class DependencyManifestTests(unittest.TestCase):
    def test_deployment_declares_the_same_runtime_dependencies(self):
        root = Path(__file__).resolve().parents[1]
        manifest = tomllib.loads((root / 'pyproject.toml').read_text(encoding='utf-8'))
        requirements = {
            line.strip()
            for line in (root / 'requirements.txt').read_text(encoding='utf-8').splitlines()
            if line.strip() and not line.lstrip().startswith('#')
        }
        self.assertEqual(set(manifest['project']['dependencies']), requirements)
        self.assertIn('fastapi==0.128.2', manifest['project']['dependencies'])
        self.assertEqual(manifest['tool']['vercel']['entrypoint'], 'index:app')

from pathlib import Path
import sys
import tomllib
import unittest
from unittest.mock import patch

from backend.helpers import external_env


class PackagingTests(unittest.TestCase):
    def test_release_metadata(self):
        project = tomllib.loads(Path('pyproject.toml').read_text())['project']
        name, version = project['authors'][0]['name'], project['version']
        windows = Path('packaging/installer.iss').read_text()
        ios = Path('apps/ios/project.yml').read_text()
        self.assertIn(f'AppPublisher={name}\n', windows)
        self.assertIn(f'AppVersion={version}\n', windows)
        self.assertIn(f'NSHumanReadableCopyright: "{name}"', ios)
        self.assertIn(f'MARKETING_VERSION: {version}\n', ios)
        self.assertIn(f"'v{version} · Check for updates", Path('static/main.js').read_text(encoding='utf8'))

    def test_linux_system_libraries(self):
        env = {'LD_LIBRARY_PATH': '/opt/bundle', 'LANG': 'en_US.UTF-8'}
        with patch.object(sys, 'platform', 'linux'), patch.object(sys, 'frozen', True, create=True):
            self.assertEqual(external_env(env), {'LANG': 'en_US.UTF-8'})
            env['LD_LIBRARY_PATH_ORIG'] = '/opt/system'
            self.assertEqual(external_env(env), {'LD_LIBRARY_PATH': '/opt/system', 'LANG': 'en_US.UTF-8'})
            self.assertEqual(env['LD_LIBRARY_PATH'], '/opt/bundle')
        self.assertEqual(external_env(env), env)

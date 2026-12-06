import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import secrets_store


class SecretTests(unittest.TestCase):
    def test_encrypted_roundtrip_and_delete(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(secrets_store, 'ROOT', Path(folder)):
            for service in ('deepseek', 'apimart'):
                secrets_store.save(service, 'fake-secret-roundtrip')
                self.assertNotIn(b'fake-secret-roundtrip', secrets_store.location(service).read_bytes())
                self.assertEqual(secrets_store.load(service), 'fake-secret-roundtrip')
                secrets_store.save(service, '')
                self.assertEqual(secrets_store.load(service), '')

    def test_workbench_does_not_load_sellersprite_credentials(self):
        with self.assertRaisesRegex(ValueError, '未知密钥服务'):
            secrets_store.location('sellersprite')

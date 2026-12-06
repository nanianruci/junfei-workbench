import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import publication_skirt_attributes as repair


class SupplierCompositionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        folder = Path(self.temp.name)
        self.url = 'https://detail.1688.com/offer/123.html'
        supplier = {'url': self.url, 'title': 'A字长款裙', 'attributes': {
            '货号': 'A0185', '图案': 'PU', '材质成分': '涤纶（聚酯纤维）:100%'}, 'retrievedAt': '2026-12-04T07:49:07Z'}
        sha = hashlib.sha256(json.dumps({k: supplier[k] for k in ('url', 'title', 'attributes')}, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        image = folder / 'size.jpg'
        image.write_bytes(b'supplier-size-image-fixture')
        image_sha = hashlib.sha256(image.read_bytes()).hexdigest()
        packet = folder / 'source.json'
        packet.write_text(json.dumps({'supplier': supplier, 'supplierSizeEvidence': {
            'sourceUrl': self.url, 'sourceScope': 'A0185', 'sha256': image_sha}}, ensure_ascii=False), encoding='utf-8')
        self.source = {'goods': {'description': 'Material: 100% polyester; PU/faux-leather appearance'},
            'publicationFacts': {'supplierModelNumber': 'A0185', 'boundSupplierSource': {
                'sourceUrl': self.url, 'sourceFactsSha256': sha, 'retrievedAt': supplier['retrievedAt']}}}
        self.value = {'kind': 'bound_supplier_declared_composition', 'supplierVerified': False,
            'manufacturerVerified': False, 'sourceUrl': self.url, 'sourceFactsSha256': sha,
            'supplierModelNumber': 'A0185', 'observedAt': supplier['retrievedAt'],
            'sourceField': '材质成分', 'sourceValue': '涤纶（聚酯纤维）:100%',
            'coatingAndBaseSeparatelySpecified': False, 'components': [{'percent': 100, 'material': 'Polyester'}],
            'artifacts': [{'role': 'bound_supplier_facts', 'path': str(packet), 'sha256': hashlib.sha256(packet.read_bytes()).hexdigest()},
                          {'role': 'supplier_size_chart', 'path': str(image), 'sha256': image_sha}]}

    def test_supplier_declaration_normalizes_without_user_confirmation(self):
        self.assertEqual(repair.composition(self.value, self.url, self.source), '100% Polyester')

    def test_changed_identity_and_unobserved_ratios_rejected(self):
        for key, value in [('sourceFactsSha256', 'a' * 64), ('sourceUrl', self.url + '?other'),
                           ('supplierModelNumber', 'other'), ('sourceValue', '100% PU'),
                           ('manufacturerVerified', True), ('coatingAndBaseSeparatelySpecified', True),
                           ('userMessage', 'invented confirmation'), ('components', [{'percent': 100, 'material': 'PU'}])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                candidate = copy.deepcopy(self.value)
                candidate[key] = value
                repair.composition(candidate, self.url, self.source)

    def test_changed_evidence_file_rejected(self):
        Path(self.value['artifacts'][0]['path']).write_text('{}', encoding='utf-8')
        with self.assertRaises(ValueError):
            repair.composition(self.value, self.url, self.source)

    def test_changed_frozen_material_rejected(self):
        self.source['goods']['description'] = 'Material: 100% PU'
        with self.assertRaises(ValueError):
            repair.composition(self.value, self.url, self.source)

    def test_previous_explicit_confirmation_retained(self):
        value = {'kind': 'user_confirmed_source_composition', 'supplierVerified': False,
            'sourceUrl': self.url, 'userMessage': 'confirmed composition', 'confirmedAt': '2026-12-04',
            'components': [{'percent': 95, 'material': 'Polyester'}, {'percent': 5, 'material': 'Elastane'}],
            'artifacts': [{'path': 'historic-evidence.json', 'sha256': 'a' * 64}]}
        self.assertEqual(repair.composition(value, self.url), '95% Polyester, 5% Elastane')

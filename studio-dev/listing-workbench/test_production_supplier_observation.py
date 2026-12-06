import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import production_supplier_observation as production


class Queue:
    def __init__(self):
        self.calls = []
        self.events = set()
        self.paused = False
        self.value = {'status': 'collected', 'id': 'original-capture', 'supplier': {'capturedAt': '2026-11-30T00:00:00Z'}}
    def canonical(self, url):
        if url != 'https://detail.1688.com/offer/123.html':
            raise ValueError('foreign url')
        return url
    def valid_supplier(self, value, url):
        return value.get('url') == url and value.get('title') == 'original valid supplier'
    def item(self, url):
        return copy.deepcopy(self.value)
    def status(self):
        return {'paused': self.paused}
    def request(self, url, *, refresh=None):
        self.calls.append(copy.deepcopy(refresh))
        assert refresh is not None, 'No unjournalled initialization or browser request'
        path = production.app_paths.DATA / 'production-supplier-observations' / (refresh['requestId'] + '.json')
        assert path.is_file(), 'Intent must precede queue request'
        self.events.add(refresh['requestId'])
        self.value['status'] = 'queued'
        return self.item(url)


class ProductionSupplierObservationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.patch = patch.object(production, 'app_paths', SimpleNamespace(DATA=self.folder))
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.controller = {'accountId': 1, 'enabled': True, 'activeProductId': 'original',
            'executionMode': 'current_chat_serial_existing_archives', 'batchCheckpoint': str(self.folder / 'batch-checkpoint.json')}
        self.write_controller()
        (self.folder / 'backlog-with-original-jobs.json').write_text(json.dumps([{'id': 'original'}]), encoding='utf-8')
        self.workspace = {'products': [{'id': 'original', 'sku': 'ORIGINAL-PARENT', 'sourceUrl': 'https://detail.1688.com/offer/123.html',
            'sourceImport': {'supplier': {'url': 'https://detail.1688.com/offer/123.html', 'title': 'original valid supplier'}},
            'selectionHandoff': {'sha256': 'immutable-handoff', 'bundle': {'original': True}}}]}
        self.data = {'url': 'https://detail.1688.com/offer/123.html', 'productionObservation': {
            'productId': 'original', 'requestId': 'production-observation-123', 'reason': 'Verify current actual colour sizes, stock and quotation before production'}}
        self.queue = Queue()

    def write_controller(self):
        (self.folder / 'continuous-production-controller.json').write_text(json.dumps(self.controller), encoding='utf-8')

    def test_same_original_refresh_preserves_handoff_and_scope(self):
        before = copy.deepcopy(self.workspace)
        reply = production.request(1, self.workspace, self.data, self.queue)
        self.assertEqual(reply['id'], 'original-capture')
        self.assertTrue(reply['handoffUnchanged'])
        self.assertEqual(self.workspace, before)
        self.assertEqual(self.queue.calls[0]['captureId'], 'original-capture')
        self.assertEqual(self.queue.calls[0]['capturedAt'], '2026-11-30T00:00:00Z')

    def test_unknown_reply_reuses_original_refresh_event(self):
        production.request(1, self.workspace, self.data, self.queue)
        production.request(1, self.workspace, self.data, self.queue)
        self.assertEqual(len(self.queue.events), 1)
        self.assertEqual(self.queue.calls[0], self.queue.calls[1])

    def test_result_never_refreshes_or_updates_product(self):
        production.request(1, self.workspace, self.data, self.queue)
        self.queue.value['status'] = 'collected'
        reply = production.result(1, self.workspace, self.data, self.queue)
        self.assertEqual(reply['status'], 'collected')
        self.assertEqual(len(self.queue.calls), 1)

    def test_disabled_foreign_account_or_other_active_archive_rejected(self):
        for key, value in [('enabled', False), ('accountId', 2), ('activeProductId', 'other')]:
            with self.subTest(key=key):
                old = self.controller[key]
                self.controller[key] = value
                self.write_controller()
                with self.assertRaises(ValueError):production.request(1, self.workspace, self.data, self.queue)
                self.controller[key] = old
        self.assertEqual(self.queue.calls, [])

    def test_missing_from_original_batch_rejected(self):
        (self.folder / 'backlog-with-original-jobs.json').write_text('[]', encoding='utf-8')
        with self.assertRaises(ValueError):production.request(1, self.workspace, self.data, self.queue)

    def test_foreign_supplier_and_missing_original_parent_rejected(self):
        for field, value in [('sku', ''), ('sourceUrl', 'https://detail.1688.com/offer/999.html')]:
            before = copy.deepcopy(self.workspace)
            self.workspace['products'][0][field] = value
            with self.assertRaises(ValueError):production.request(1, self.workspace, self.data, self.queue)
            self.workspace = before

    def test_reused_request_cannot_change_reason_or_source(self):
        production.request(1, self.workspace, self.data, self.queue)
        self.data['productionObservation']['reason'] = 'different input'
        with self.assertRaises(ValueError):production.request(1, self.workspace, self.data, self.queue)

    def test_unknown_queue_id_is_never_replaced(self):
        production.request(1, self.workspace, self.data, self.queue)
        self.queue.value['id'] = 'replacement'
        with self.assertRaises(ValueError):production.result(1, self.workspace, self.data, self.queue)

    def test_existing_unknown_request_is_joined_without_new_refresh(self):
        self.queue.value['status'] = 'reading'
        reply = production.request(1, self.workspace, self.data, self.queue)
        self.assertEqual(reply['status'], 'reading')
        self.assertEqual(self.queue.calls, [])

    def test_manual_or_unknown_global_pause_blocks_new_observation(self):
        self.queue.paused = True
        with self.assertRaises(ValueError):production.request(1, self.workspace, self.data, self.queue)
        self.assertEqual(self.queue.calls, [])

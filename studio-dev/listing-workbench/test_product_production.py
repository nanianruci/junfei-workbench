import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

import product_production as queue


class ProductionQueueTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(temporary)
        self.enterContext(patch.object(queue.app_paths, 'DATA', self.root))
        self.enterContext(patch.object(queue.erp, 'ROOT', self.root / 'erp-collection'))
        self.worker = self.enterContext(patch.object(queue, 'ensure_worker'))
        self.target = {'id': 'target', 'marketplace': 'US', 'store': 'test'}
        self.enterContext(patch.object(queue.erp, 'destinations', return_value=[self.target]))
        self.products = [{'id': pid, 'sku': pid.upper(), 'market': 'US'} for pid in ('newer', 'older')]
        self.state = {'products': self.products, 'copy': {}, 'reviews': {}}
        self.write_state(initial=True)

    def write_state(self, *, initial=False):
        with closing(sqlite3.connect(self.root / 'studio.sqlite3')) as conn, conn:
            if initial:
                conn.execute('CREATE TABLE workspace(id INTEGER PRIMARY KEY, revision INTEGER, body TEXT)')
                conn.execute('INSERT INTO workspace VALUES(1,1,?)', (json.dumps(self.state),))
            else:
                conn.execute('UPDATE workspace SET revision=revision+1, body=?', (json.dumps(self.state),))

    def test_batch_is_oldest_first_and_repeated_click_reuses_id(self):
        jobs = queue.enqueue(7, {'productIds': ['newer', 'older']})['jobs']
        self.assertEqual([job['productId'] for job in jobs], ['older', 'newer'])
        self.assertEqual(queue.enqueue(7, {'productId': 'older'})['jobs'][0]['id'], jobs[0]['id'])
        self.assertEqual(queue.overview(8)['jobs'], [])
        self.assertEqual(queue.head(7)['productId'], 'older')

    def test_unverified_handoff_is_skipped_without_blocking_ready_batch_items(self):
        self.products[1]['selectionHandoff'] = {'schemaVersion': 1}
        self.write_state()
        overview = queue.overview(7)
        self.assertFalse(overview['supplierChecks']['older']['ready'])
        with self.assertRaisesRegex(ValueError, '货源规格待核对'):
            queue.enqueue(7, {'productId': 'older'})
        result = queue.enqueue(7, {'productIds': ['older', 'newer']})
        self.assertEqual([job['productId'] for job in result['jobs']], ['newer'])
        self.assertEqual([item['productId'] for item in result['skipped']], ['older'])
        self.assertEqual(queue.head(7)['productId'], 'newer')

    def test_blocked_head_keeps_position_and_requires_explicit_continuation(self):
        queue.enqueue(7, {'productId': 'older'})
        with patch.object(queue, 'prepare', side_effect=ValueError('缺少尺码表')):
            self.assertTrue(queue.tick(7))
        queue.enqueue(7, {'productIds': ['older', 'newer']})
        self.assertFalse(queue.tick(7))
        original = queue.head(7)
        self.assertEqual(original['status'], 'blocked')
        self.assertEqual(original['error'], '缺少尺码表')
        retried = queue.enqueue(7, {'productId': 'older'})['jobs'][0]
        self.assertEqual(retried['id'], original['id'])
        self.assertEqual(retried['status'], 'queued')

    def test_listing_images_export_and_only_verified_erp_completes(self):
        import delivery_export
        import image_engine_gallery

        self.products[1]['engineGallerySelection'] = {'contentSha256': 'prepared'}
        self.write_state()
        queue.enqueue(7, {'productIds': ['older', 'newer']})
        listing = {'title': 'A' * 60, 'description': 'A description', 'terms': 'search words',
                   'bullets': '\n'.join(f'feature {i}' for i in range(5))}
        result = {'id': 'listing', 'status': 'queued'}
        draft = {'id': 'draft-job', 'productId': 'older', 'parentSku': 'OLDER',
                 'destinationId': 'target', 'status': 'running', 'phase': '正在核对', 'published': False}
        def prepare(job, *_):
            queue.save(job, stage='listing')
        saved = Mock(side_effect=[None, draft, draft, {**draft, 'status': 'verified',
                      'draftId': '101', 'verifiedAt': 2}])
        with (patch.object(queue, 'prepare', side_effect=prepare),
              patch.object(queue.listing_jobs, 'list_jobs', return_value=[]),
              patch.object(queue.listing_jobs, 'start', return_value=result) as generate,
              patch.object(queue.listing_jobs, 'status', return_value={**result, 'status': 'applied'}),
              patch.object(image_engine_gallery, 'resolve') as read_gallery,
              patch.object(delivery_export, 'build', return_value=b'isolated archive'),
              patch('agent_erp_collection.saved_job', saved),
              patch.object(queue.erp, 'start', return_value=draft) as create_draft,
              patch.object(queue.erp, 'public', side_effect=lambda job: job)):
            queue.tick(7)
            queue.tick(7)
            self.assertEqual(queue.head(7)['listingJobId'], 'listing')
            self.state['copy']['older-US'] = listing
            self.write_state()
            queue.tick(7)
            queue.tick(7)
            queue.tick(7)
            queue.tick(7)
            queue.tick(7)
            self.assertEqual(queue.head(7)['productId'], 'older')
            self.assertEqual(queue.overview(7)['jobs'][0]['status'], 'running')
            queue.tick(7)
            queue.tick(7)
        self.assertEqual(queue.head(7)['productId'], 'newer')
        finished = queue.overview(7)['jobs'][0]
        self.assertEqual((finished['status'], finished['draftId']), ('completed', '101'))
        generate.assert_called_once()
        read_gallery.assert_called_once()
        create_draft.assert_called_once()

    def test_unknown_draft_uses_original_task_only_after_explicit_continue(self):
        queue.enqueue(7, {'productId': 'older'})
        original = queue.head(7)
        queue.save(original, stage='erp', erpJobId='original')
        draft = {'id': 'original', 'productId': 'older', 'parentSku': 'OLDER',
                 'destinationId': 'target', 'status': 'needs_reconciliation', 'phase': '对账'}
        with (patch('agent_erp_collection.saved_job', return_value=draft),
              patch.object(queue.erp, 'public', return_value=draft),
              patch.object(queue.erp, 'start', return_value=draft) as native):
            queue.tick(7)
            native.assert_not_called()
            self.assertEqual(queue.head(7)['status'], 'blocked')
            queue.enqueue(7, {'productId': 'older'})
            queue.tick(7)
            queue.tick(7)
            native.assert_called_once()
            self.assertEqual(native.call_args.kwargs,
                             {'expected_job_id': 'original', 'resume_existing': True})
        self.assertEqual(queue.head(7)['erpJobId'], 'original')

    def test_restarted_queue_never_adopts_a_replacement_for_its_original_erp_task(self):
        queue.enqueue(7, {'productId': 'older'})
        queue.save(queue.head(7), status='running', stage='erp', erpJobId='original', resumeDraft=True)
        replacement = {'id': 'replacement', 'parentSku': 'OLDER', 'status': 'verified',
                       'draftId': '202', 'verifiedAt': 1, 'published': False}
        with (patch('agent_erp_collection.saved_job', return_value=replacement),
              patch.object(queue.erp, 'start') as native):
            queue.start_workers()
            self.worker.assert_called_with(7)
            queue.tick(7)
            native.assert_not_called()
        job = queue.head(7)
        self.assertEqual((job['status'], job['erpJobId']), ('blocked', 'original'))
        self.assertNotIn('draftId', job)

    def test_restarted_queue_adopts_a_native_commit_missing_from_its_checkpoint(self):
        queue.enqueue(7, {'productId': 'older'})
        queue.save(queue.head(7), status='running', stage='erp')
        original = {'id': 'native-commit', 'parentSku': 'OLDER', 'status': 'verified',
                    'draftId': '101', 'verifiedAt': 1, 'published': False}
        with (patch('agent_erp_collection.saved_job', return_value=original),
              patch.object(queue.erp, 'start') as native):
            queue.tick(7)
            native.assert_not_called()
        job = queue.overview(7)['jobs'][0]
        self.assertEqual((job['status'], job['erpJobId'], job['draftId']), ('completed', 'native-commit', '101'))

    def test_native_transaction_cannot_restart_a_concurrent_unknown_task(self):
        unknown = {'id': 'concurrent', 'parentSku': 'OLDER', 'productId': 'older',
                   'status': 'needs_reconciliation', 'destinationId': 'target'}
        with queue.erp.connect() as conn, conn:
            conn.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?)',
                         ('concurrent', 7, 'older', 'target', unknown['status'], json.dumps(unknown)))
        data = {'productId': 'older', 'destinationId': 'target'}
        with patch.object(queue.erp.threading, 'Thread') as worker:
            with self.assertRaisesRegex(ValueError, '原 ERP 任务'):
                queue.erp.start(7, self.state, data, expected_job_id='original')
            result = queue.erp.start(7, self.state, data, resume_existing=False)
            worker.assert_not_called()
        self.assertEqual((result['id'], result['status']), ('concurrent', 'needs_reconciliation'))

    def test_existing_verified_draft_is_archived_without_starting_another_job(self):
        draft = {'id': 'original', 'productId': 'older', 'parentSku': 'OLDER', 'accountId': 7,
                 'destinationId': 'target', 'status': 'verified', 'draftId': '101',
                 'verifiedAt': 1, 'published': False}
        with queue.erp.connect() as conn, conn:
            conn.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?)',
                         ('original', 7, 'older', 'target', 'verified', json.dumps(draft)))
        self.assertEqual(queue.enqueue(7, {'productId': 'older'})['jobs'], [])
        self.assertEqual(queue.overview(7)['drafts'][0]['draftId'], '101')
        self.assertEqual(queue.overview(8)['drafts'], [])

    def test_master_is_fully_checked_before_releasing_single_variant_main(self):
        import production_images as images
        calls = []
        def obtain(job, product, key, groups, chart, tasks, master):
            calls.append(key)
            return key + '-task'
        def validate(selection, product, *, master_only):
            self.assertTrue(master_only)
            self.assertEqual(selection['variants'], [])
            calls.append('validated master')
        with (patch.object(images, 'candidates', return_value=[]),
              patch.object(images, 'obtain', side_effect=obtain),
              patch.object(images.gallery, 'freeze', side_effect=validate)):
            job = {'id': 'prod'}
            result = images.selection(job, {'id': 'older'}, ({'blue': {}, 'red': {}}, 'blue', {}),
                                      lambda record, **changes: record.update(changes))
        self.assertEqual(calls, ['blue', 'validated master', 'red'])
        self.assertEqual(result['variantImagePolicy'], images.gallery.SHARED_SECONDARY)
        self.assertEqual(result['variants'], [{'colorKey': 'red', 'slots': [{'taskId': 'red-task', 'resultIndex': 0}]}])

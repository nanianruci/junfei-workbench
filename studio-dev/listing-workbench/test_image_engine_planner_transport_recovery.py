import copy
import sqlite3
from types import SimpleNamespace
import unittest

import image_engine_planner_transport_recovery as recovery
from image_engine_suite_revision import digest


class PlannerTransportRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.message = '读取 Codex 上游响应失败: error decoding response body'
        self.diagnostic = {'id': 'a' * 32, 'httpStatus': 502, 'provider': 'Codex Tools',
            'path': '/v1/chat/completions', 'message': self.message, 'retrySubmitted': False, 'rawResponseSaved': False}
        self.base = {'id': 'original', 'productId': 'product', 'status': 'failed',
            'error': 'Codex Tools HTTP 502：' + self.message + '；错误记录 ' + 'a' * 32 + '，未自动重试',
            'request': {'mode': 'suite', 'count': 7, 'sourceDetailPolicy': 'source-grounded-details-v1',
                'templateExecutionPolicy': 'official-artwork-v1', 'references': ['original-source'], 'referenceSha256': ['b' * 64],
                'apparelSuite': {'slots': [{'kind': k} for k in ['white', 'seller', 'seller', 'ins', 'ins', 'ins', 'size']]}},
            'sourceDetailContract': {'policy': 'source-grounded-details-v1', 'digest': 'original-contract'}, 'results': []}
        self.checked = []

    def validate(self, base=None, diagnostic=None):
        recovery.assert_eligible(base or self.base, {'id': 'product'}, diagnostic or self.diagnostic,
            lambda contract, refs: self.checked.append((copy.deepcopy(contract), copy.deepcopy(refs))))

    def test_recorded_preimage_planner_failure_preserves_returned_analysis(self):
        before = copy.deepcopy(self.base)
        self.validate()
        self.assertEqual(self.base, before)
        self.assertEqual(self.checked[0][1], ['b' * 64])

    def test_output_unknown_or_generation_started_cannot_retry(self):
        for field in ('results', 'pending', 'attempts', 'automaticCorrections', 'providerJobId', 'plan',
                      'plannerProposal', 'backgroundPlates', 'sourceMainProductionStarted', 'skuBinding'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                candidate = copy.deepcopy(self.base)
                candidate[field] = {'existing': True}
                self.validate(candidate)

    def test_foreign_product_missing_analysis_and_used_scope_rejected(self):
        for key, value in [('productId', 'foreign'), ('sourceDetailContract', None),
                           ('plannerTransportRecovery', {'already': True}), ('status', 'running')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                candidate = copy.deepcopy(self.base)
                candidate[key] = value
                self.validate(candidate)

    def test_timeouts_missing_original_response_or_other_http_errors_rejected(self):
        for key, value in [('httpStatus', 504), ('rawResponseSaved', True), ('retrySubmitted', True),
                           ('path', '/v1/images/edits'), ('provider', 'other')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                diagnostic = copy.deepcopy(self.diagnostic)
                diagnostic[key] = value
                self.validate(diagnostic=diagnostic)

    def test_submission_intents_are_checked_by_original_product_and_task(self):
        def database():
            connection = sqlite3.connect(':memory:')
            connection.execute('CREATE TABLE submission_attempts(product_id TEXT,slot TEXT)')
            connection.execute('INSERT INTO submission_attempts VALUES(?,?)', ('product', 'image-engine-original-slot-0'))
            return connection
        with self.assertRaises(ValueError):recovery.assert_no_image_intents(self.base, database)

    def armed(self):
        task = copy.deepcopy(self.base)
        task[recovery.FIELD] = {'policy': recovery.POLICY, 'originalSnapshot': copy.deepcopy(self.base),
            'originalDigest': digest(self.base), 'requestDigest': digest(task['request']),
            'sourceContractDigest': digest(task['sourceDetailContract']), 'phase': 'queued'}
        calls = []
        def model(*args):
            self.assertIn('intent', task[recovery.FIELD])
            calls.append(args)
            return {'shots': [{'example': 'original planner output'}]}
        return task, SimpleNamespace(save=lambda task: None, json_model=model), calls

    def test_one_planner_call_and_idempotent_returned_output_reuse(self):
        task, engine, calls = self.armed()
        before = copy.deepcopy(task['request'])
        a = recovery.plan(task, engine, 'original direction', {'context': 'unchanged'}, ['original source'])
        b = recovery.plan(task, engine, 'original direction', {'context': 'unchanged'}, ['original source'])
        self.assertEqual(a, b)
        self.assertEqual(len(calls), 1)
        self.assertEqual(task['request'], before)
        self.assertEqual(task['id'], 'original')

    def test_lost_second_planner_response_never_calls_again(self):
        task, engine, calls = self.armed()
        def fail(*args):
            calls.append(args)
            raise ValueError('second recorded upstream failure')
        engine.json_model = fail
        with self.assertRaises(ValueError):recovery.plan(task, engine, 'd', {}, [])
        with self.assertRaisesRegex(ValueError, '未知'):recovery.plan(task, engine, 'd', {}, [])
        self.assertEqual(len(calls), 1)

    def test_modified_original_recipe_or_returned_contract_rejected(self):
        for field in ('request', 'sourceDetailContract'):
            task, engine, calls = self.armed()
            task[field]['changed'] = True
            with self.assertRaises(ValueError):recovery.plan(task, engine, 'd', {}, [])
            self.assertEqual(calls, [])

    def test_modified_returned_plan_rejected_without_model_call(self):
        task, engine, calls = self.armed()
        recovery.plan(task, engine, 'd', {}, [])
        task[recovery.FIELD]['returnedProposal']['changed'] = True
        with self.assertRaises(ValueError):recovery.plan(task, engine, 'd', {}, [])
        self.assertEqual(len(calls), 1)

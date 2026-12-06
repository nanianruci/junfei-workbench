import unittest
from unittest.mock import patch
import test_image_tools as fixtures
import image_tools as tools


class LiveShareTests(unittest.TestCase):
    setUp=fixtures.DurableToolIntents.setUp
    tearDown=fixtures.DurableToolIntents.tearDown
    request=fixtures.DurableToolIntents.request
    def test_different_request_ids_share_one_exact_live_worker(self):
        one=tools.start(self.request(),{'id':'p'});one['status']='running';one['modelIntents']=[{'status':'pending'}];tools.save(one)
        two=tools.start({**self.request(),'requestId':'second-live-request'},{'id':'p'})
        self.assertEqual(one['id'],two['id']);self.assertEqual(self.t.call_count,1)
        self.assertEqual(tools.get(one['id'])['requestId'],'stable-request-id')

    def test_dead_worker_remains_blocked(self):
        one=tools.start(self.request(),{'id':'p'});one['status']='running';one['modelIntents']=[{'status':'pending'}];tools.save(one);tools.ACTIVE.clear()
        with self.assertRaisesRegex(ValueError,'未核对'):tools.start({**self.request(),'requestId':'second-dead-request'},{'id':'p'})
        self.assertEqual(self.t.call_count,1)

    def test_same_image_other_product_remains_blocked(self):
        one=tools.start(self.request(),{'id':'p'});one['status']='running';one['modelIntents']=[{'status':'pending'}];tools.save(one)
        with self.assertRaisesRegex(ValueError,'未核对'):tools.start({**self.request(),'requestId':'other-product-request'},{'id':'other'})

    def test_changed_route_or_processor_remains_blocked(self):
        one=tools.start(self.request(),{'id':'p'});one['status']='running';one['modelIntents']=[{'status':'pending'}];tools.save(one)
        for field,value in(('visionIdentity',{'provider':'other'}),('processorVersion','old')):
            row={**one,field:value};tools.save(row)
            with self.assertRaisesRegex(ValueError,'未核对'):tools.start({**self.request(),'requestId':'changed-route-request'},{'id':'p'})
        self.assertEqual(self.t.call_count,1)

    def test_same_source_different_target_remains_blocked(self):
        one=tools.start(self.request(),{'id':'p'});one['status']='running';one['modelIntents']=[{'status':'pending'}];tools.save(one)
        with self.assertRaisesRegex(ValueError,'未核对'):tools.start({**self.request(),'requestId':'other-target-request','target':'#ffffff'},{'id':'p'})

    def test_parent_upgrade_cannot_be_replaced_with_unrelated_live_row(self):
        one=tools.start(self.request(),{'id':'p'});one['status']='running';one['modelIntents']=[{'status':'pending'}];tools.save(one)
        with self.assertRaisesRegex(ValueError,'未核对'):tools.start({**self.request(),'requestId':'parent-new-request','parentTaskId':'not-this-parent'},{'id':'p'})

    def test_other_unknown_row_cannot_be_hidden_by_live_worker(self):
        one=tools.start(self.request(),{'id':'p'});one['status']='running';one['modelIntents']=[{'status':'pending'}];tools.save(one)
        unknown={**one,'id':'unknown-row','requestId':'unknown-request','signature':'other-original-intent','status':'failed','modelIntents':[{'status':'unknown'}]};tools.save(unknown)
        with self.assertRaisesRegex(ValueError,'未核对'):tools.start({**self.request(),'requestId':'cannot-hide-unknown'},{'id':'p'})
        self.assertEqual(self.t.call_count,1)

    def test_same_product_changed_subject_cannot_reuse_old_model_input(self):
        one=tools.start(self.request(),{'id':'p','name':'actual pants'});one['status']='running';one['modelIntents']=[{'status':'pending'}];tools.save(one)
        with self.assertRaisesRegex(ValueError,'未核对'):tools.start({**self.request(),'requestId':'changed-subject-request'},{'id':'p','name':'actual cardigan'})
        self.assertEqual(self.t.call_count,1)

import json,sqlite3,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from contextlib import closing
import source_main_cutout as cutout
from foreground_native_frame import VERSION

class ExplicitFrameTests(unittest.TestCase):
    def setup_recipe(self):
        return {'mode':'suite','mainProductionPolicy':'original-source-main-v1','apparelSuite':{'counts':{'white':1}},'sourceDetailPolicy':'source-grounded-details-v1','fidelityPolicy':{'garmentKind':'lower'},'referenceSha256':['new-source']}
    def test_freeze_is_explicit_and_original_tasks_are_not_migrated(self):
        with tempfile.TemporaryDirectory() as folder:
            db=Path(folder)/'tasks.db'
            with closing(sqlite3.connect(db))as c:c.execute('create table tasks(body text)');c.commit()
            class Engine:db=staticmethod(lambda:sqlite3.connect(db))
            old=self.setup_recipe();new=self.setup_recipe()
            cutout.freeze_request({'sourceMainBackgroundPolicy':cutout.POLICY},old,'p',Engine)
            cutout.freeze_request({'sourceMainBackgroundPolicy':cutout.POLICY,'apparelSuite':{'sourceMainFramingPolicy':VERSION}},new,'p',Engine)
            self.assertNotIn('sourceMainFramingPolicy',old);self.assertEqual(new['sourceMainFramingPolicy'],VERSION)
            with closing(sqlite3.connect(db))as c:c.execute('insert into tasks values (?)',(json.dumps({'requestId':'previous','productId':'p','request':new}),));c.commit()
            with self.assertRaisesRegex(ValueError,'同原图已有'):
                cutout.freeze_request({'sourceMainBackgroundPolicy':cutout.POLICY,'apparelSuite':{'sourceMainFramingPolicy':VERSION}},self.setup_recipe(),'p',Engine)
    def test_unknown_policy_is_rejected_before_any_model_or_task_call(self):
        with self.assertRaisesRegex(ValueError,'未知'):
            cutout.freeze_request({'sourceMainBackgroundPolicy':cutout.POLICY,'apparelSuite':{'sourceMainFramingPolicy':'anything'}},self.setup_recipe(),'p',object())
    def test_renderer_uses_same_verified_geometry_utility_without_default_change(self):
        with patch('foreground_native_frame.frame',return_value=('native','geometry'))as frame:
            self.assertEqual(cutout.framed('white','mask','box',VERSION),('native','geometry'))
            frame.assert_called_once_with('white','mask','box')
        with patch('source_main_rectangular.frame',return_value=('square','old'))as frame:
            class Image:width=600;height=1000
            self.assertEqual(cutout.framed(Image(),'mask','box'),('square','old'))
            frame.assert_called_once()
if __name__=='__main__':unittest.main()

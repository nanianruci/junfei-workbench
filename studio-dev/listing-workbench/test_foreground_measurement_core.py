import copy,threading,unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
import numpy as np
import foreground_measurement_core as core
import source_main_cutout as cutout
from image_engine_suite_revision import digest

def failed():
    qa={**{k:k not in core.BAD for k in cutout.FLAGS},'garmentBox':[.2,.1,.8,.9],
        'issues':['The measurement mask has a thin selected streak into source background.'],'observations':'photo and alpha complete'}
    return {'id':'a'*32,'productId':'p','status':'failed','error':'original rejected mask','request':{'count':1,'mode':'suite','sourceMainBackgroundPolicy':cutout.POLICY,
        'sourceMainFramingPolicy':'verified-foreground-native-frame-v1','fidelityPolicy':{'garmentKind':'lower'}},
        'sourceMainProductionStarted':{'0':True},'sourceMainMaskReviews':{'0':qa},'sourceMainInstanceSelection':{'accepted':True,'attempts':[{'number':1}]},
        'sourceMainArtifacts':{'0':{'sourceUrl':'source','sourceSha256':'source-sha','files':{'sourceMask':{'url':'mask','sha256':'mask-sha'},
            'foregroundAlpha':{'url':'alpha','sha256':'alpha-sha'},'whiteComposite':{'url':'white','sha256':'white-sha'}},'backgroundMatte':{'immutable':'matte'}}}}

class CoreTests(unittest.TestCase):
    def mask(self):
        mask=Image.new('L',(1000,1200));draw=ImageDraw.Draw(mask);draw.rectangle((200,150,800,1050),fill=255);draw.line((180,800,200,800),fill=255,width=1);return mask
    def test_fixed_core_removes_connected_single_pixel_streak_without_new_pixels(self):
        mask=self.mask();new,stats=core.candidate(mask)
        self.assertEqual(new.getpixel((185,800)),0);self.assertFalse((np.asarray(new)>np.asarray(mask)).any())
        self.assertEqual(stats['photoPixelsEdited'],0);self.assertEqual(stats['foregroundAlphaPixelsEdited'],0)
        self.assertFalse(stats['qualityApproved']);self.assertFalse(stats['manualCoordinates'])
        with self.assertRaises(ValueError):core.candidate(Image.new('L',(30,30),255))
    def test_only_unused_known_measurement_failure_is_eligible(self):
        self.assertTrue(core.eligible(failed()))
        for key in ('unknown','lost_garment','second_attempt','already_used'):
            t=failed()
            if key=='unknown':t['pending']={'unknown':True}
            if key=='lost_garment':t['sourceMainMaskReviews']['0']['completeVisibleGarmentRetained']=False
            if key=='second_attempt':t['sourceMainInstanceSelection']['attempts'].append({'number':2})
            if key=='already_used':t[core.FIELD]={'phase':'completed'}
            self.assertFalse(core.eligible(t))
    def test_original_id_failed_snapshot_and_first_production_intent_survive(self):
        t=failed();before=copy.deepcopy(t);calls=[];mask=self.mask()
        class Engine:
            LOCK=threading.RLock();ACTIVE=set();get=staticmethod(lambda tid:t);save=staticmethod(lambda t:None)
            assert_assets=staticmethod(lambda t:None);require_codex=staticmethod(lambda:None)
            asset=staticmethod(lambda url:(mask,'mask-sha')if url=='mask'else(Image.new('RGB',mask.size),'source-sha'))
            launch=staticmethod(lambda tid:calls.append(tid))
        with patch('source_main_cutout.verify_matte'):
            core.start({'productId':'p',core.ENTRY:t['id']},{'id':'p'},Engine)
            core.start({'productId':'p',core.ENTRY:t['id']},{'id':'p'},Engine)
        self.assertEqual(calls,[t['id']]);self.assertEqual(t[core.FIELD]['originalSnapshot'],before)
        self.assertEqual(t['request'],before['request']);self.assertEqual(t['sourceMainProductionStarted'],{'0':True})
        self.assertEqual(t[core.FIELD]['totalMaskReviewsAfter'],2)
    def test_protection_mask_replay_preserves_old_alpha_and_rejects_forged_measurement(self):
        old=failed();mask=self.mask();new,stats=core.candidate(mask);scope={'originalSnapshot':old,'originalDigest':digest(old),'candidate':stats,'certificate':{'policy':core.POLICY}}
        current={core.FIELD:scope};record={**core.old_record(old),'taskId':old['id'],core.FIELD:scope['certificate']}
        class Engine:
            get=staticmethod(lambda tid:current);asset=staticmethod(lambda url:(mask,'mask-sha'))
        self.assertEqual(core.protection_mask(record,Engine,Image.new('RGB',mask.size),new).tobytes(),mask.tobytes())
        bad=copy.deepcopy(record);bad['foregroundAlphaSha256']='changed'
        with self.assertRaises(ValueError):core.protection_mask(bad,Engine,Image.new('RGB',mask.size),new)
        with self.assertRaises(ValueError):core.protection_mask(record,Engine,Image.new('RGB',mask.size),mask)
if __name__=='__main__':unittest.main()

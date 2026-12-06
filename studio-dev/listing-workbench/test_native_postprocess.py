import copy,json,unittest
import numpy as np
from PIL import Image
from unittest.mock import patch
import image_fidelity as fidelity
import shared_size_chart
import image_engine_recovery as recovery

class NativeTests(unittest.TestCase):
 def test_generated_pixels_unchanged_even_for_large_measured_error(self):
  a=Image.new('RGB',(80,80),(80,140,170));b=Image.new('RGB',(80,80),(150,180,230));mask=Image.new('L',(80,80),255)
  out,receipt=fidelity.measure_native(a,b,mask,mask)
  np.testing.assert_array_equal(np.asarray(out),np.asarray(b));self.assertGreater(receipt['medianDeltaEBefore'],6)
  self.assertFalse(receipt['qualityApproved']);self.assertTrue(receipt['reviewRequired'])
 def test_size_compiler_keeps_source_values_and_binds_actual_type(self):
  chart={'style':'editorial-split-v1','units':'cm','rows':[{'size':'S','Bust':'108'}]};before=copy.deepcopy(chart)
  shot={'copy':['Size chart (cm)'],'scene':'AI initial','camera':'AI initial'}
  shared_size_chart.apply_layout(shot,chart)
  self.assertEqual(shot['copy'],['SIZE & FIT','Garment measurements / cm']);self.assertEqual(chart,before)
  self.assertEqual(shot['sizeLayoutPlannerOriginal']['copy'],['Size chart (cm)'])
 def test_unknown_failed_and_repeated_recovery_rejected(self):
  for state in ('generating','submission_unknown','failed','completed'):
   with self.assertRaises(ValueError):recovery.freeze({'productId':'p','status':state},{},'p',None)
 def test_recovery_cannot_reset_retry_counts_or_accept_other_defects(self):
  req={'mode':'suite','count':7,'references':['/x'],'referenceSha256':['a'*64]}
  rows=[{'index':i,'review':{'blocking':False}}for i in range(7)]
  rows[2].update(review={'blocking':True},rawModelOutput='/raw',raw='/bad',rawSha256='b'*64,fidelity={'colour':{'method':'source_measured_Lab_offset_keep_local_light_contrast'}})
  parent={'id':'t','productId':'p','status':'needs_revision','request':req,'results':rows,'automaticCorrections':[{'slot':2}]}
  v=recovery.freeze(parent,copy.deepcopy(req),'p',lambda url:(None,'b'*64))
  self.assertFalse(v['paidImageRetriesReset']);self.assertFalse(v['qualityThresholdsChanged'])
  changed=copy.deepcopy(req);changed['count']=6
  with self.assertRaises(ValueError):recovery.freeze(parent,changed,'p',lambda url:(None,'b'*64))
  parent['postprocessRecoveryFrom']='old'
  with self.assertRaises(ValueError):recovery.freeze(parent,req,'p',lambda url:(None,'b'*64))
if __name__=='__main__':unittest.main()

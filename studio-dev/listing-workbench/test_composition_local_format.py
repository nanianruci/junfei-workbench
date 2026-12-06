import copy,json,unittest
import image_engine_composition_recovery as recovery

class LocalFormatTests(unittest.TestCase):
 def setUp(self):
  checked={'blocking':True,'identityPreserved':True,'issues':['actual garment too small'],
   'compositionReview':{'sha256':'a'*64,'garment':{'coverage':.0841},'issues':[{'code':'GARMENT_TOO_SMALL'}]},
   'semanticReview':{'blocking':False,'composition':'previous semantic pass '*150}}
  row={'index':3,'prompt':'Complete original model instruction '+('x'*10900),'references':['/source','/template'],
   'providerJobId':'old-original-provider','review':checked}
  self.task={'id':'abc','productId':'p','status':'submission_unknown','error':'请选择支持的图片模型，并填写 1–12000 字的图片要求',
   'compositionRecoveryFrom':'parent','request':{'compositionRecovery':{'revisionSlots':[3]}},
   'results':[{'index':i}for i in(0,1,2,4,5,6)],'attempts':[row],'automaticCorrections':[{'slot':3,'maximumRetries':1}],
   'pending':{'slot':'image-engine-abc-3-automatic-quality-correction-1','productId':'p','references':row['references'],
    'prompt':row['prompt']+'\nActual correction directive\n'+json.dumps(checked,ensure_ascii=False)}}
 def test_lossless_original_instruction_and_real_findings_are_kept(self):
  old=copy.deepcopy(self.task);s=recovery.local_format_evidence(self.task,[])
  self.assertLessEqual(len(s['prompt']),12000);self.assertTrue(s['prompt'].startswith(old['attempts'][0]['prompt']))
  self.assertIn('actual garment too small',s['prompt']);self.assertIn('GARMENT_TOO_SMALL',s['prompt'])
  self.assertEqual(self.task,old);self.assertEqual(s['originalPending'],old['pending']);self.assertFalse(s['correctionCountReset'])
 def test_any_provider_journal_or_handle_blocks(self):
  with self.assertRaises(ValueError):recovery.local_format_evidence(self.task,[('submitted',)])
  self.task['providerJobId']='external'
  with self.assertRaises(ValueError):recovery.local_format_evidence(self.task,[])
 def test_other_error_normal_length_and_altered_prompt_block(self):
  for change in ('other-error','normal-length','altered-suffix','wrong-slot'):
   old=copy.deepcopy(self.task)
   if change=='other-error':self.task['error']='timeout'
   elif change=='normal-length':self.task['pending']['prompt']='short'
   elif change=='altered-suffix':self.task['pending']['prompt']+='different'
   else:self.task['pending']['slot']='unrelated'
   with self.subTest(change=change),self.assertRaises(ValueError):recovery.local_format_evidence(self.task,[])
   self.task=old
 def test_second_resume_or_reset_correction_count_blocks(self):
  self.task['localCompositionFormatRecovery']={'already':'started'}
  with self.assertRaises(ValueError):recovery.local_format_evidence(self.task,[])
  del self.task['localCompositionFormatRecovery'];self.task['automaticCorrections']=[]
  with self.assertRaises(ValueError):recovery.local_format_evidence(self.task,[])

if __name__=='__main__':unittest.main()

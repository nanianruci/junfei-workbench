import copy,sys,types,unittest
from unittest.mock import patch
from reference_generated_main import verify,POLICY
from image_engine_suite_revision import digest
class ExplicitThirdProof(unittest.TestCase):
 def setUp(self):
  self.scope={'version':POLICY,'confirmed':True,'colourKey':'navy','sourceReferenceSha256':['real'],'maximumGenerations':2,'sourcePixelsPreserved':False}
  self.base={'status':'needs_revision','request':{'referenceGeneratedMain':self.scope,'referenceSha256':['real']},'results':[{'automaticAttempt':2,'providerJobId':'second','references':['source']}],'attempts':[{'providerJobId':'first'}],'automaticCorrections':[{'slot':0}]}
  self.req={'mainProductionPolicy':POLICY,'referenceGeneratedMain':self.scope,'referenceSha256':['real'],'authorizedExtraCorrection':{'version':'explicit-one-extra-single-colour-main-v1','confirmed':True,'maximumTotalAttempts':3,'additionalImageSubmissions':1,'furtherAutomaticCorrectionAllowed':False,'qualityThresholdsChanged':False,'sourceTaskId':'base','baseDigest':digest(self.base)}}
  self.row={'automaticAttempt':3,'providerJobId':'third','explicitUserAuthorizedExtraAttempt':True,'derivedFromFailedProviderJobId':'second','references':['source']}
 def check(self):
  with patch.dict(sys.modules,{'image_engine':types.SimpleNamespace(get=lambda _:self.base)}):return verify(self.req,self.row,'navy')
 def test_byte_bound_explicit_third_allowed(self):self.assertFalse(self.check()['sourcePixelsPreserved'])
 def test_ungranted_third_rejected(self):
  self.req.pop('authorizedExtraCorrection')
  with self.assertRaises(ValueError):self.check()
 def test_changed_original_history_rejected(self):
  self.base['attempts'].append({'providerJobId':'hidden'})
  with self.assertRaises(ValueError):self.check()
 def test_cross_colour_rejected(self):
  with self.assertRaises(ValueError):
   with patch.dict(sys.modules,{'image_engine':types.SimpleNamespace(get=lambda _:self.base)}):verify(self.req,self.row,'coffee')
 def test_fourth_rejected(self):
  self.row['automaticAttempt']=4
  with self.assertRaises(ValueError):self.check()
 def test_separately_bound_fourth_keeps_three_originals(self):
  third={'status':'needs_revision','request':copy.deepcopy(self.req),'results':[copy.deepcopy(self.row)],
    'attempts':copy.deepcopy(self.base['attempts']+self.base['results']),
    'automaticCorrections':copy.deepcopy(self.base['automaticCorrections']),
    'extraCorrectionAudit':{'totalMainAttempts':3},'sourceGenerationLedger':[{'attempt':i}for i in(1,2,3)]}
  fourth=copy.deepcopy(self.req);fourth['authorizedExtraCorrection'].update(maximumTotalAttempts=4,sourceTaskId='third',baseDigest=digest(third))
  result=copy.deepcopy(self.row);result.update(automaticAttempt=4,providerJobId='fourth',derivedFromFailedProviderJobId='third')
  with patch.dict(sys.modules,{'image_engine':types.SimpleNamespace(get=lambda key:{'base':self.base,'third':third}[key])}):
   self.assertFalse(verify(fourth,result,'navy')['sourcePixelsPreserved'])
   third['sourceGenerationLedger'].pop()
   with self.assertRaises(ValueError):verify(fourth,result,'navy')
 def test_fifth_rejected(self):
  self.row['automaticAttempt']=5
  with self.assertRaises(ValueError):self.check()
 def test_fifth_requires_bound_repair_image_and_complete_original_chain(self):
  third={'status':'needs_revision','request':copy.deepcopy(self.req),'results':[copy.deepcopy(self.row)],'attempts':copy.deepcopy(self.base['attempts']+self.base['results']),'automaticCorrections':copy.deepcopy(self.base['automaticCorrections']),'extraCorrectionAudit':{'totalMainAttempts':3},'sourceGenerationLedger':[{'attempt':i}for i in(1,2,3)]}
  req4=copy.deepcopy(self.req);req4['authorizedExtraCorrection'].update(maximumTotalAttempts=4,sourceTaskId='third',baseDigest=digest(third));req4['correctedMainContext']={'version':'context'}
  row4=copy.deepcopy(self.row);row4.update(automaticAttempt=4,providerJobId='fourth',derivedFromFailedProviderJobId='third',image='candidate')
  fourth={'status':'needs_revision','request':req4,'results':[row4],'attempts':copy.deepcopy(third['attempts']+third['results']),'automaticCorrections':copy.deepcopy(self.base['automaticCorrections']),'extraCorrectionAudit':{'totalMainAttempts':4},'sourceGenerationLedger':[{'attempt':i}for i in(1,2,3,4)],'correctedMainContextAudit':{'oldFailuresAndFourGenerationsPreserved':True}}
  req5=copy.deepcopy(req4);req5.pop('correctedMainContext');req5['authorizedExtraCorrection'].update(maximumTotalAttempts=5,sourceTaskId='fourth',baseDigest=digest(fourth),repairBaseUrl='candidate',repairBaseSha256='sha')
  row5=copy.deepcopy(row4);row5.update(automaticAttempt=5,providerJobId='fifth',derivedFromFailedProviderJobId='fourth',references=['source','candidate'])
  engine=types.SimpleNamespace(get=lambda key:{'base':self.base,'third':third,'fourth':fourth}[key],asset=lambda _:('image','sha'))
  with patch.dict(sys.modules,{'image_engine':engine}):
   self.assertFalse(verify(req5,row5,'navy')['sourcePixelsPreserved'])
   req5['authorizedExtraCorrection']['repairBaseSha256']='changed'
   with self.assertRaises(ValueError):verify(req5,row5,'navy')
if __name__=='__main__':unittest.main()

import unittest
from unittest.mock import patch
import review_insights as reviews

class ReviewTests(unittest.TestCase):
 def test_evidence_ids_checked(self):
  report={'market':'UK','samples':[{'id':'R1','asin':'B0FVS1X3SP','text':'Too small'}]}
  with patch('review_insights.provider.research_json',return_value={'keywords':[],'themes':[{'category':'pain_point','title':'Sizing','evidenceIds':['R999'],'recommendation':'check size'},{'category':'pain_point','title':'Sizing','evidenceIds':['R1'],'recommendation':'check size'}]}):
   result=reviews.analyse({'report':report,'facts':{}})
  self.assertEqual(len(result['themes']),1);self.assertEqual(result['themes'][0]['evidenceIds'],['R1'])
 def test_empty_samples_never_call_model(self):
  with patch('review_insights.provider.research_json') as model:
   with self.assertRaises(ValueError):reviews.analyse({'report':{'market':'UK','samples':[]}})
   model.assert_not_called()
 def test_site_scoping(self):
  product={'reviewResearch':{'UK':{'analysis':{'themes':[{'title':'Sizing'}]}}}}
  self.assertEqual(reviews.context(product,'US'),{});self.assertEqual(len(reviews.context(product,'UK')['themes']),1)

if __name__=='__main__':unittest.main()

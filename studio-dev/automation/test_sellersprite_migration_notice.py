import json,unittest
from unittest.mock import patch
import sellersprite

class MigrationNoticeTests(unittest.TestCase):
 def wrapped(self,value):return json.dumps('\n'+sellersprite.V1_MIGRATION_NOTICE+json.dumps(value,ensure_ascii=False),ensure_ascii=False)
 def test_ordinary_envelope_is_unchanged(self):
  payload={'code':'OK','data':{'items':[{'keyword':'hooded cardigan','searches':623}]}}
  self.assertEqual(sellersprite.decode_tool_text(json.dumps(payload)),payload)
 def test_exact_notice_wrapped_envelope_preserves_data(self):
  payload={'code':'OK','data':{'asin':'B000000001','parent':'B000000002','variationList':[{'asin':'B000000003'}]}}
  self.assertEqual(sellersprite.decode_tool_text(self.wrapped(payload)),payload)
 def test_unknown_prose_missing_json_and_trailing_data_are_rejected(self):
  for text in [json.dumps('Untrusted text {"code":"OK","data":{}}'),json.dumps(sellersprite.V1_MIGRATION_NOTICE),self.wrapped({'code':'OK','data':{}})[:-1]+'x"',json.dumps([]),json.dumps('plain text')]:
   with self.subTest(text=text[:40]),self.assertRaises(ValueError):sellersprite.decode_tool_text(text)
 def test_provider_errors_and_invalid_data_still_fail(self):
  c=sellersprite.Client('test');c.tools={'asin_detail':{'inputSchema':{'properties':{'asin':{}}}}}
  for value in [{'code':'ERROR_VISIT_MAX','data':{}},{'code':'OK','data':[]},{'code':'OK','data':None}]:
   response={'content':[{'type':'text','text':self.wrapped(value)}]}
   with self.subTest(value=value),patch.object(c,'rpc',return_value=response),self.assertRaises(ValueError):c._call_remote('asin_detail',{'asin':'B000000001'})
 def test_real_tool_call_preserves_request_and_identity(self):
  c=sellersprite.Client('test');c.tools={'asin_detail':{'inputSchema':{'properties':{'asin':{},'marketplace':{}},'required':['asin','marketplace']}}}
  args={'asin':'B000000001','marketplace':'US'}
  with patch.object(c,'rpc',return_value={'content':[{'type':'text','text':self.wrapped({'code':'OK','data':{'asin':'B000000001'}})}]})as rpc:
   self.assertEqual(c._call_remote('asin_detail',args),{'asin':'B000000001'})
   self.assertEqual(rpc.call_args.args[1]['arguments'],args)

if __name__=='__main__':unittest.main()

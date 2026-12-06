"""Probe authentication with an empty, non-generative request; never sends product data."""
import json,re,uuid,datetime,sys
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
ROOT=Path(__file__).resolve().parent.parent
store=json.loads((Path.home()/'AppData/Roaming/com.carry.codex-tools/accounts.json').read_text(encoding='utf-8-sig'))
accounts=[a for a in store['accounts'] if a.get('apiProxyEnabled') is not False]
assert len(accounts)==1 and accounts[0]['sourceKind']=='chatgpt'
account=accounts[0];auth=account['authJson'];auth=json.loads(auth) if isinstance(auth,str) else auth
tokens=auth.get('tokens') or {};token=tokens['access_token'];account_id=tokens.get('account_id') or account['accountId']
endpoint='https://chatgpt.com/backend-api/codex/images/edits'
user_agent='Python-urllib/3.12' if '--workbench-agent' in sys.argv else 'codex_cli_rs/0.144.0'
request=Request(endpoint,data=b'{}',headers={'Authorization':'Bearer '+token,'ChatGPT-Account-Id':account_id,
 'Accept':'application/json','Content-Type':'application/json','User-Agent':user_agent,
 'Originator':'codex_cli_rs','Version':'0.144.0','session-id':str(uuid.uuid4())})
report={'checkedAt':datetime.datetime.now().isoformat(),'method':'POST','path':'/backend-api/codex/images/edits',
 'purpose':'authentication and invalid-body validation only','userAgent':user_agent,'requestBody':{},'generationRequested':False,'productDataSent':False}
try:
 try:response=urlopen(request,timeout=20)
 except HTTPError as e:response=e
 raw=response.read(32768).decode('utf-8',errors='replace')
 plain=re.sub(r'<(script|style)\b[^>]*>.*?</\1>','',raw,flags=re.S|re.I)
 plain=re.sub(r'\s+',' ',re.sub('<[^>]*>',' ',plain)).strip()
 for secret in (token,account_id):plain=plain.replace(secret,'[已隐藏]')
 plain=re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}','[账号已隐藏]',plain)
 plain=re.sub(r'\b(?:\d{1,3}\.){3}\d{1,3}\b','[地址已隐藏]',plain)
 plain=re.sub(r'[A-Za-z0-9._~+/=-]{24,}','[长标识已隐藏]',plain)
 report.update(status=response.code,contentType=response.headers.get('Content-Type'),server=response.headers.get('server'),
  mitigated=response.headers.get('cf-mitigated'),message=plain[:2500])
except (URLError,TimeoutError) as e:report['connectionError']=type(e).__name__
suffix='-workbench-agent' if '--workbench-agent' in sys.argv else ''
(ROOT/('outputs/native-image-validation-diagnosis-20261105'+suffix+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))

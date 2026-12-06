"""Explicit cached-offer revisit, through the unchanged durable FIFO/browser."""
import hashlib,json,re,time
from contextlib import closing

def request(url,intent,q):
 url=q.canonical(url)
 if(not isinstance(intent,dict)or set(intent)!={'requestId','captureId','capturedAt','reason'}
    or not isinstance(intent['requestId'],str)or not re.fullmatch(r'[A-Za-z0-9_-]{16,100}',intent['requestId'])
    or not all(isinstance(intent[k],str)and intent[k].strip()for k in('captureId','capturedAt','reason'))
    or len(intent['reason'])>500):raise ValueError('复查须绑定原采集ID/采集时间、明确原因和持久请求编号')
 with closing(q.connect())as conn,conn:
  conn.execute('BEGIN IMMEDIATE')
  if not q._scope_enabled(conn,q.SCOPE)or not q._account_active():raise ValueError('当前账号不可新增采集复查')
  row=conn.execute('SELECT * FROM captures WHERE scope=? AND url=?',(q.SCOPE,url)).fetchone()
  if row is None or row['id']!=intent['captureId']:raise ValueError('原采集不属于当前账号此货源')
  found=False
  for(ev,)in conn.execute("SELECT body FROM capture_events WHERE scope=? AND kind='explicit_cached_offer_refresh'",(q.SCOPE,)):
   old=json.loads(ev)
   if old['intent']['requestId']==intent['requestId']:
    if old['intent']!=intent or old['url']!=url:raise ValueError('复查请求编号已用于不同输入')
    found=True;break
  if not found:
   g=q.gate(conn)
   if row['state']!='collected'or g.get('active')==row['id']:raise ValueError('原货源仍在处理或未知；仅沿原采集对账')
   body=json.loads(row['body'])
   if not q.valid_supplier(body,url)or body.get('capturedAt',body.get('retrievedAt'))!=intent['capturedAt']:raise ValueError('原采集版本已变化，不能重复复查或覆盖旧观察')
   q._event(conn,row,'explicit_cached_offer_refresh',intent=intent,url=url,previousBody=row['body'],previousBodySha256=hashlib.sha256(row['body'].encode()).hexdigest(),previousCreated=row['created'])
   # Re-enter at the FIFO tail. Do not touch global nextAt, browser, active,
   # pauses, run IDs or another account. Preserve old body until new receipt.
   conn.execute("UPDATE captures SET state='queued',created=? WHERE id=?",(time.time(),row['id']))
 q.kick()
 return q.item(url)

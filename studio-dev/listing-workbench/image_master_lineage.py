"""Reuse a passed variant only when a formal detail revision kept its source bytes."""
import hashlib,json

def require_unchanged(master,variant,slot,engine):
 import image_engine_detail_revision as revision
 source_id=variant.get('sourceTaskId');expected_sha=variant.get('sourceSha256');cursor=master;seen=set()
 for _ in range(8):
  if cursor.get('id')in seen:raise ValueError('母版版本来源循环')
  seen.add(cursor['id'])
  if cursor['id']==source_id:return {'sourceTaskId':source_id,'currentMasterTaskId':master['id'],'sourceSha256':expected_sha,'unchangedSlot':slot,'sourceBytesReused':True}
  scope=cursor.get('request',{}).get('detailTemplateRevision')or{}
  if not scope.get('baseTaskId')or str(slot)in scope.get('leaves',{}):raise ValueError('旧颜色图位的母版实际改变，不能继承通过')
  parent=engine.get(scope['baseTaskId'])
  if(cursor.get('status')!='completed'or parent.get('status')!='completed'or parent.get('productId')!=master.get('productId')or revision.digest(parent)!=scope.get('baseDigest')):raise ValueError('正式母版来源/冻结快照已改变')
  a=cursor.get('results',[]);b=parent.get('results',[])
  if not 0<=slot<len(a)or not 0<=slot<len(b):raise ValueError('旧母版缺少实际图位')
  if any(engine.asset(row['image'])[1]!=expected_sha for row in(a[slot],b[slot])):raise ValueError('旧颜色来源图位的实际像素字节改变')
  for field in('providerJobId','rawSha256','templateExecution','review'):
   if a[slot].get(field)!=b[slot].get(field):raise ValueError('未变图位的原模型/模板/质检回执改变')
  ra=cursor['request'];rb=parent['request']
  if ra.get('referenceSha256')!=rb.get('referenceSha256')or ra.get('apparelSuite',{}).get('productFacts')!=rb.get('apparelSuite',{}).get('productFacts'):raise ValueError('原真实商品参考或事实改变')
  cursor=parent
 raise ValueError('母版来源链超过有界范围')

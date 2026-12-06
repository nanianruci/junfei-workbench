"""One actual-pixel waist visibility audit; operator layout is not product truth."""
import copy,hashlib,json,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest,passed
VERSION='single-source-bound-waist-visibility-audit-v1'

def visibility_established(evidence):
 return isinstance(evidence,dict)and evidence.get('unknownWaistConstructionVisible')is False and evidence.get('visibleWaistFeatures')==[]

def start(data,product,engine):
 import image_provider,image_engine_gallery as gallery,reference_generated_main
 if set(data)!={'productId','auditMainWaistVisibility'}or data['productId']!=product['id']:raise ValueError('腰部证据核实只接受原任务号')
 with engine.LOCK,closing(engine.db())as conn:
  rid=hashlib.sha256((VERSION+':'+str(data['auditMainWaistVisibility'])).encode()).hexdigest()
  old=conn.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
  if old:return json.loads(old[0])
  base=engine.get(data['auditMainWaistVisibility']);rows=base.get('results',[]);req=base['request']
  if(base['productId']!=product['id']or base['status']!='needs_revision'or base.get('pending')
   or req.get('waistVisibilityAudit')or req.get('count')!=1 or len(rows)!=1
   or rows[0].get('automaticAttempt')!=5 or rows[0].get('compositionReview',{}).get('pass')is not True
   or any(rows[0].get('review',{}).get(k)is not True for k in('identityPreserved','patternPlacementMatched','sourceColourMatched'))
   or rows[0].get('review',{}).get('sourceStructureMatched')is not False
   or not all('waist'in i.lower()or'sourcestructurematched'in i.lower()for i in rows[0]['review']['issues'])):
   raise ValueError('仅核实其余原检查已过、唯一腰部可见性分歧的最终主图')
  engine.assert_assets(base);gallery.provider_checked(rows[0],{j['id']:j for j in image_provider.jobs()['jobs']})
  reference_generated_main.verify(req,rows[0],req['referenceGeneratedMain']['colourKey'])
  recipe=copy.deepcopy(req);recipe['waistVisibilityAudit']={'version':VERSION,'sourceTaskId':base['id'],'parentDigest':digest(base),'imageSha256':engine.asset(rows[0]['image'])[1],'newImageGenerations':0,'maximumEvidenceCalls':1,'maximumFinalReviews':1,'qualityThresholdsChanged':False}
  task={k:copy.deepcopy(v)for k,v in base.items()if k not in('id','requestId','request','signature','status','error','created','updated','completed','leaseUntil')}
  task.update(id=uuid.uuid4().hex,requestId=rid,request=recipe,signature=digest(recipe),version=VERSION,status='queued',created=time.time())
  engine.require_codex();engine.save(task)
 engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
 scope=task['request']['waistVisibilityAudit'];base=engine.get(scope['sourceTaskId']);row=task['results'][0]
 if digest(base)!=scope['parentDigest']or engine.asset(row['image'])[1]!=scope['imageSha256']or task.get('waistAuditStarted'):raise ValueError('原回执变化或核实已经执行')
 task['waistAuditStarted']=True;task['waistAuditHistory']=[copy.deepcopy(row)];engine.save(task)
 evidence=engine.json_model('Independently examine the actual supplier photographs FIRST and the current candidate LAST. '
  'Determine what trouser WAIST CONSTRUCTION is actually visible, without assuming the position of a waist from an exposed side outline. '
  'Inspect for an exposed finished upper waist edge, elastic gathers, drawstring, fly, waist closure or waist seam. '
  'Distinguish visible ribbed trouser side/thigh fabric and an occluding sleeve from an exposed waistband. '
  'Do not treat an operator preference for which part of a top covers a hidden waist as evidence about the real product. '
  'Return {unknownWaistConstructionVisible:bool|null,visibleWaistFeatures:[str],occludingObject:str,observations:str}. '
  'Use true for any visibly exposed unverified waist finish, false ONLY if the waist construction is clearly occluded, '
  'and null if the pixels cannot establish visibility. No desired answer is supplied; uncertainty must remain uncertainty.',
  {'sourceCount':len(task['request']['references']),'candidateImageSha256':scope['imageSha256'],'pixelChanges':0},task['request']['references']+[row['image']],VERSION)
 task['waistVisibilityEvidence']=evidence;engine.save(task)
 if not visibility_established(evidence):
  task.update(status='needs_revision',completed=time.time());task['waistAuditOutcome']='visible_or_uncertain_keep_original_failure';engine.save(task);return
 # The original BODY-vs-SLEEVE placement was assistant art direction, not a
 # supplier construction fact or a user-required layout. Keep actual limits.
 task['request']['brief']=('Current product main: two actual unworn Navy pieces on pure white, source-matched short collared pullover '
  'and full-length wide-leg trousers. Clear natural overlapping arrangement is allowed. Preserve the actual source colour, '
  'fine ribs, short top proportions, long sleeves with narrow wrist finishes, three physical buttons and empty buttonholes. '
  'Keep all required garment boundaries and both trouser hems complete within at least 3% margins. '
  'All unverified waist CONSTRUCTION must remain occluded by the actual top; either its torso or its sleeve can provide that occlusion. '
  'Do not invent or expose an unverified finished waistband, elastic, tie, fly or closure. No person, accessory or text. '
  'Earlier assistant BODY-vs-SLEEVE placement suggestions are superseded art direction only. Independently assess every actual '
  'source structure, colour, pattern, proportion and numeric composition requirement; the visibility audit does not imply an overall pass.')
 row['shot']=copy.deepcopy(row['shot']);row['shot']['scene']=task['request']['brief']
 row.pop('review',None);row.pop('compositionReview',None);task['signature']=digest(task['request']);engine.save(task)
 engine.review(task,row,task['request']['references'][row['shot']['sourceIndex']])
 task['waistAuditOutcome']='independent_final_review_returned';task.update(status='completed'if passed(row)else'needs_revision',completed=time.time());engine.save(task)

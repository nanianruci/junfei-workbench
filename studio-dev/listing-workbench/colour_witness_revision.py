"""A single material-evidence tool upgrade of a proven v3 palette failure.

The original image's automatic correction remains consumed. The new tool can
make one image with new raw-pixel evidence; it cannot retry or upgrade itself.
"""
import copy,hashlib,json

def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def frozen_old(task):return {k:task.get(k)for k in('id','productId','status','request','results','attempts','automaticCorrections','targetAppearance')}

def freeze(task_id,current,recipe,product_id,get):
 if not task_id:raise ValueError('真实色料工具接续需要原失败任务')
 old=get(task_id);v=old.get('request',{}).get('generatedColourVariant')or{};rows=old.get('results')or[]
 if old.get('productId')!=product_id or old.get('status')!='needs_revision'or old.get('pending')or len(rows)!=1:raise ValueError('真实色料仅接续当前同款明确失败，不接续未知或已过检')
 if v.get('version')=='target-primary-colour-variant-v1':
  import target_primary_colour as transport
  p=v.get('predecessor')or{};original=get(p.get('taskId'));prior=original.get('request',{}).get('generatedColourVariant')or{}
  if(prior.get('version')!='source-grounded-colour-variant-v3'or original.get('productId')!=product_id
   or original.get('status')!='needs_revision'or original.get('pending')or original.get('targetMaterialWitness')
   or digest(transport.frozen(original))!=p.get('digest')or old.get('automaticCorrections')!=original.get('automaticCorrections')
   or any(v.get(k)!=prior.get(k)for k in('sourceTaskId','sourceResultIndex','targetColour','sourceSha256','targetReferenceSha256'))):
   raise ValueError('参考顺序失败未绑定原v3或已用真实色料，不能再次派生色料任务')
 elif v.get('version')!='source-grounded-colour-variant-v3':raise ValueError('真实色料不接续v4、已用色料或其他策略')
 if any(v.get(k)!=current.get(k)for k in('sourceTaskId','sourceResultIndex','targetColour','sourceSha256','targetReferenceSha256')):raise ValueError('真实色料接续不得变更母版、图位或目标原图')
 q=rows[0].get('review')or{}
 flags=('identityPreserved','sameProductVariant','materialPreserved','allGarmentInstancesRecoloured','protectedContentPreserved','sourceLayoutPreserved','textCorrect','sourceStructureMatched','patternPlacementMatched')
 if rows[0].get('compositionReview',{}).get('pass')is not True:raise ValueError('原技术构图门禁未通过，不是单纯取色问题')
 if q.get('blocking')is not True or not q.get('issues')or any(q.get(k)is not True for k in flags)or(q.get('targetColourMatched')is not False and q.get('sourceColourMatched')is not False):raise ValueError('原失败不是结构完整、仅真实颜色不匹配')
 if current.get('template')and q.get('templateFollowed')is not True:raise ValueError('原模板版式未过检，不能当取色问题接续')
 if current.get('slotKind')=='white'and q.get('whiteBackgroundCorrect')is not True:raise ValueError('原白底未过检')
 if len(old.get('automaticCorrections',[]))!=1 or old['automaticCorrections'][0].get('slot')!=0:raise ValueError('原一次自动纠正记录不完整，不重置额度')
 return {'taskId':old['id'],'digest':digest(frozen_old(old)),'automaticCorrectionAlreadyUsed':True,'newToolImageMaximum':1,'newEvidencePolicy':'target-pattern-pixels-v1'}

def verify_inheritance(task,get):
 p=task['request']['generatedColourVariant']['predecessor'];old=get(p['taskId'])
 if digest(frozen_old(old))!=p['digest']:raise ValueError('原失败或纠正台账改变')
 if task.get('automaticCorrections')!=old.get('automaticCorrections'):raise ValueError('原自动纠正次数被重置或改写')
 return old

def inherit(task,get,save):
 if task.get('colourToolRevisionInherited'):verify_inheritance(task,get);return
 p=task['request']['generatedColourVariant']['predecessor'];old=get(p['taskId'])
 if digest(frozen_old(old))!=p['digest']:raise ValueError('原失败图位已改变')
 task['automaticCorrections']=copy.deepcopy(old['automaticCorrections'])
 task['attempts']=copy.deepcopy(old.get('attempts',[]))+[dict(copy.deepcopy(old['results'][0]),candidateRole='prior_tool_palette_failure')]
 task['targetAppearance']=copy.deepcopy(old.get('targetAppearance'))
 task['colourToolRevisionInherited']={'sourceTaskId':old['id'],'sourceDigest':p['digest'],'oldTaskChanged':False,'automaticRetriesReset':False,'newToolImageMaximum':1}
 save(task)

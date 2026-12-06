"""An unchanged independently checked main in a genuinely completed new suite."""
from image_engine_suite_revision import digest,passed,replacement_entries,VERSION
def verify(result,source,proof,engine):
 if (not isinstance(proof,dict)or set(proof)!={'version','sourceTaskId','sourceResultIndex','sourceTaskDigest','sourceRowDigest','assembledTaskId'}
  or proof.get('version')!='source-main-completed-suite-assembly-v1'or proof.get('sourceTaskId')!=source['id']
  or type(proof.get('sourceResultIndex'))is not int or proof['sourceResultIndex']!=0
  or digest(source)!=proof.get('sourceTaskDigest')or source.get('status') not in ('needs_revision','completed')
  or result.get('originTaskId')!=source['id']or result.get('originResultIndex')!=0):raise ValueError('原片主图组合来源、原任务或图位不一致')
 original=source['results'][0];clean={k:v for k,v in result.items()if k not in('sourceMainAssemblyProof','originTaskId','originResultIndex')}
 if (clean!=original or digest(original)!=proof['sourceRowDigest']or not passed(original)
  or original.get('compositionReview',{}).get('pass')is not True):raise ValueError('组合不得修改主图字节或继承失败主图')
 task=engine.get(proof['assembledTaskId']);scope=task.get('request',{}).get('suiteRevision')or{}
 localized=scope.get('changeType')=='market-text-localization'
 slots=scope.get('localizedSlots',[]) if localized else [entry['slot']for entry in replacement_entries(scope)]if scope else []
 allowed_slots=(1,2,3,4,5) if localized else (3,4,5)
 if (task.get('id')==source['id']or task.get('productId')!=source.get('productId')or task.get('status')!='completed'
  or task.get('suiteRevisionFrom')!=source['id']or scope.get('version')!=VERSION
  or scope.get('baseTaskId')!=source['id']or scope.get('baseDigest')!=proof['sourceTaskDigest']
  or (not localized and source.get('status')!='needs_revision')
  or not slots or any(slot not in allowed_slots for slot in slots)or task.get('plan')!=scope.get('plan')
  or not any(row==result for row in task.get('results',[]))
  or len(task.get('results',[]))!=7 or any(not passed(r)for r in task['results'])
  or task.get('lifestyleSetReview',{}).get('blocking')is not False
  or task['lifestyleSetReview'].get('issues')or len(task['lifestyleSetReview'].get('pairs',[]))!=3
  or any(any(pair.get(k)is not True for k in('sceneDistinct','modelDistinct','presentationDistinct'))for pair in task['lifestyleSetReview']['pairs'])):raise ValueError('组合套图未真实完成全部七图和三对检查，不授予原片交付权限')
 if localized:__import__('image_engine_market_text').source_contract(task,engine)
 return {'sourceTaskStatus':source['status'],'deliveryTaskId':task['id'],'sourcePixelsUnchanged':True}

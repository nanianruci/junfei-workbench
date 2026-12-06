"""Resolve original contracts through an immutable, exact seven-image assembly.

No model requests, pixel operations, task writes or approval changes occur here.
"""
import copy
import source_detail_contract as details
from image_engine_suite_revision import VERSION,ORDER,digest,passed,replacement_digest,replacement_entries,replacement_lineage

def resolve(task,engine):
 req=task.get('request')or{};scope=req.get('suiteRevision')
 if not scope:
  details.assert_contract(task.get('sourceDetailContract'),req.get('referenceSha256',[]))
  return copy.deepcopy(task['sourceDetailContract']),None
 if scope.get('changeType')=='market-text-localization':
  return __import__('image_engine_market_text').source_contract(task,engine)
 entries=replacement_entries(scope)
 slots=[entry['slot']for entry in entries]
 if(scope.get('version')!=VERSION or scope.get('changeType')!='new-template-design'
  or not slots or any(type(slot)is not int or slot not in(3,4,5)for slot in slots)or slots!=sorted(set(slots))
  or task.get('status')not in('reviewing','completed') or req.get('mode')!='suite' or req.get('count')!=7
  or scope.get('oldFailuresPreserved')is not True or scope.get('paidImageRetriesReset')is not False
  or scope.get('qualityThresholdsChanged')is not False):raise ValueError('原图契约缺失且不属于可核实的原七图组合')
 base=engine.get(scope['baseTaskId'])
 leaves={entry['slot']:engine.get(entry['replacementTaskId'])for entry in entries}
 if(digest(base)!=scope.get('baseDigest')or base.get('productId')!=task.get('productId')
  or base.get('status')!='needs_revision'or base.get('suiteRevisionFrom')or base.get('pending')
  or any(digest(leaf)!=replacement_digest(scope,leaf['id'])or leaf.get('productId')!=task.get('productId')
         or leaf.get('status')!='completed'or leaf.get('pending')for leaf in leaves.values())
  or task.get('suiteRevisionFrom')!=base['id']
  or any(task.get(key)!=value for key,value in replacement_lineage(scope).items())
  or task.get('plan')!=scope.get('plan')):raise ValueError('原七图或新单图的不可变来源已改变')
 hashes=req.get('referenceSha256');refs=req.get('references')
 if not hashes or not refs or len(refs)!=len(hashes):raise ValueError('组合缺少冻结原图')
 for original in[base,*leaves.values()]:
  origin_req=original.get('request')or{}
  if origin_req.get('referenceSha256')!=hashes or origin_req.get('sourceDetailPolicy')!=details.POLICY:raise ValueError('组合与原任务的同序原图或细节策略不同')
  details.assert_contract(original.get('sourceDetailContract'),hashes)
  origin_refs=origin_req.get('references')or[]
  if len(origin_refs)!=len(hashes)or any(engine.asset(url)[1]!=sha for url,sha in zip(origin_refs,hashes)):raise ValueError('原始商品文件已改变')
 if req.get('sourceDetailPolicy')!=details.POLICY or any(engine.asset(url)[1]!=sha for url,sha in zip(refs,hashes)):raise ValueError('组合原图已改变')
 before=base.get('results')or[];rows=task.get('results')or[]
 if(len(before)!=7 or len(rows)!=7 or [r.get('index')for r in before]!=list(range(7))
  or [i for i,r in enumerate(before)if not passed(r)]!=slots
  or any(len(leaf['results'])!=1 or not passed(leaf['results'][0])for leaf in leaves.values())
  or [s.get('apparelKind')for s in task['plan'].get('shots',[])]!=ORDER):raise ValueError('组合的六张原通过图与新单图不完整')
 for i,actual in enumerate(rows):
  owner=leaves.get(i,base);origin_index=0 if i in leaves else i
  original=owner['results'][origin_index];expected=copy.deepcopy(original)
  expected.update(index=i,originTaskId=owner['id'],originResultIndex=origin_index)
  if i in leaves:expected['shot']=copy.deepcopy(scope['plan']['shots'][i])
  elif original.get('productionMethod')=='verified-source-pixel-main-v1':
   expected['sourceMainAssemblyProof']={'version':'source-main-completed-suite-assembly-v1','sourceTaskId':base['id'],'sourceResultIndex':i,'sourceTaskDigest':scope['baseDigest'],'sourceRowDigest':digest(original),'assembledTaskId':task['id']}
  if actual!=expected or engine.asset(actual['image'])[1]!=req.get('assetSha256',{}).get(actual['image']):raise ValueError('组合图像、原质检或逐字段来源已改变')
 contract=base['sourceDetailContract']
 if task.get('sourceDetailContract')is not None and task['sourceDetailContract']!=contract:raise ValueError('组合已保存的细节契约与原契约不同')
 if 'replacements' in scope:
  lineage={'replacements':[{**entry,'replacementTaskDigest':replacement_digest(scope,entry['replacementTaskId']),
      'replacementContractDigest':leaves[entry['slot']]['sourceDetailContract']['digest']}for entry in entries]}
 else:
  leaf=leaves[scope['slot']]
  lineage={'replacementTaskId':leaf['id'],'replacementTaskDigest':scope['replacementDigest'],
           'replacementContractDigest':leaf['sourceDetailContract']['digest']}
 proof={'version':'immutable-suite-source-contract-v1','baseTaskId':base['id'],'baseTaskDigest':scope['baseDigest'],**lineage,'sourceContractDigest':contract['digest'],'sourceSha256':copy.deepcopy(hashes),'resultDigests':[digest(x)for x in rows],'originalTasksUnchanged':True,'newModelCalls':0,'qualityThresholdsChanged':False}
 if task.get('sourceDetailContractAssemblyProof')is not None and task['sourceDetailContractAssemblyProof']!=proof:raise ValueError('组合原图契约来源证明已改变')
 return copy.deepcopy(contract),proof

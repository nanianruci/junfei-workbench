"""Bind a data-only size slot's legacy source context, never fabricate photo truth."""
import copy,hashlib,json
POLICY='verified-data-only-size-source-context-v1'

def canonicalize(value,recipe):
 result=copy.deepcopy(value);suite=recipe.get('apparelSuite')or{};chart=suite.get('sizeChart')or{};shots=result.get('shots')if isinstance(result,dict)else None;slots=suite.get('slots')or[]
 if(recipe.get('sizeRenderingPolicy')!='verified-typeset-v1'or recipe.get('sizeLayoutCompiler')!='layout-contract-v2'
    or recipe.get('count')!=7 or chart.get('style')!='measurement-table-v1'or not chart.get('sourceEvidence')
    or not chart.get('source')or not chart.get('columns')or not chart.get('rows')
    or not isinstance(shots,list)or len(shots)!=7 or len(slots)!=7
    or [s.get('kind')for s in slots]!=['white','seller','seller','ins','ins','ins','size']):return result
 primary=suite.get('primaryReferenceIndex');refs=recipe.get('references')or[]
 if type(primary)is not int or not 0<=primary<len(refs):return result
 if any(not isinstance(s,dict)or type(s.get('sourceIndex'))is not int or not 0<=s['sourceIndex']<len(refs)for s in shots[:6]):return result
 last=shots[6]
 if not isinstance(last,dict)or last.get('kind')!='size'or 'sourceIndex'not in last:return result
 original=last['sourceIndex'];evidence=chart.get('sourceEvidence')or{}
 supplier_index=(type(original)is int and original>=len(refs)
  and original==evidence.get('sourceImageIndex')
  and isinstance(evidence.get('sourceImage'),str)and evidence['sourceImage'].startswith('/uploads/')
  and isinstance(evidence.get('sha256'),str)and len(evidence['sha256'])==64
  and evidence.get('sourceUrl')==chart.get('source'))
 if original is not None and not supplier_index:return result
 if last.get('layout')!='feature'or not isinstance(last.get('evidence'),str)or not last['evidence'].strip():return result
 last.update(sourceIndex=primary,sizeSourceContext={'policy':POLICY,'originalSourceIndex':original,'role':'legacy source context only; no photograph is rendered or used as measurement truth','measurementSource':chart['source'],'frozenChartSha256':hashlib.sha256(json.dumps(chart,sort_keys=True,ensure_ascii=False).encode()).hexdigest()})
 return result

def recoverable(parent):
 req=parent.get('request')or{}
 if(parent.get('status')!='failed'or parent.get('results')or parent.get('pending')or parent.get('providerJobId')
    or parent.get('error')!='分镜未绑定具体商品图'or req.get('reusedPlan')or req.get('reusedGeneration')
    or parent.get('sourceMainProductionStarted')or parent.get('sourceMainArtifacts')or parent.get('plan')
    or parent.get('attempts')or parent.get('automaticCorrections')):return False
 proposal=parent.get('plannerProposal');fixed=canonicalize(proposal,req)
 if not isinstance(fixed,dict)or fixed==proposal:return False
 if fixed['shots'][:6]!=proposal['shots'][:6]:return False
 return fixed['shots'][6].get('sizeSourceContext',{}).get('policy')==POLICY

def inherited_contract(parent):
 import source_detail_contract as detail
 req=parent['request'];value=parent.get('sourceDetailContract');detail.assert_contract(value,req['referenceSha256'])
 return copy.deepcopy(value)

def validated_reuse(data,recipe,engine):
 reused=recipe.get('reusedPlan')or{};identifier=data.get('reusePlanTaskId')
 if not identifier:return None
 parent=engine.get(identifier)
 if(not recoverable(parent)or reused.get('parentTaskId')!=identifier or reused.get('sizeSourceWirePolicy')!=POLICY
    or reused.get('sourceDetailContract')!=inherited_contract(parent)
    or reused.get('proposal')!=parent.get('plannerProposal')):raise ValueError('原片白底只可复用尚未生产的完整尺码格式失败原策划')
 original=parent['plannerProposal']['shots'][6]['sourceIndex']
 if type(original)is int:
  evidence=parent['request']['apparelSuite']['sizeChart']['sourceEvidence']
  if engine.asset(evidence['sourceImage'])[1]!=evidence['sha256']:
   raise ValueError('供应商尺码图原编号没有匹配的真实原文件SHA')
 return identifier

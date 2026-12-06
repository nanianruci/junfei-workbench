"""Target-first edit transport; checked master guides layout, not the old palette."""
import copy,hashlib,json

VERSION='target-primary-colour-variant-v1'

def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def frozen(task):return {k:task.get(k)for k in('id','productId','status','request','results','attempts','automaticCorrections','targetAppearance','targetMaterialWitness')}

def predecessor(task_id,v,product_id,get):
 if not task_id:return None
 old=get(task_id);o=old.get('request',{}).get('generatedColourVariant')or{};rows=old.get('results')or[]
 if old.get('productId')!=product_id or old.get('status')!='needs_revision'or len(rows)!=1 or o.get('version')not in('source-grounded-colour-variant-v3','source-grounded-target-witness-v4'):raise ValueError('主参考顺序接续仅采用同款明确颜色失败，不接续未知或同一新策略')
 if any(v.get(k)!=o.get(k)for k in('sourceTaskId','sourceResultIndex','targetColour','sourceSha256','targetReferenceSha256')):raise ValueError('主参考顺序改版不得变更商品、母版、图位或目标照片')
 q=rows[0].get('review')or{};required=('identityPreserved','sameProductVariant','materialPreserved','allGarmentInstancesRecoloured','protectedContentPreserved','sourceLayoutPreserved','textCorrect','sourceStructureMatched','patternPlacementMatched')
 if q.get('blocking')is not True or not q.get('issues')or any(q.get(k)is not True for k in required)or(q.get('targetColourMatched')is not False and q.get('sourceColourMatched')is not False):raise ValueError('原失败不只是真实颜色不匹配')
 if rows[0].get('compositionReview',{}).get('pass')is not True:raise ValueError('原技术构图未通过')
 if(v.get('template')and q.get('templateFollowed')is not True)or(v.get('slotKind')=='white'and q.get('whiteBackgroundCorrect')is not True):raise ValueError('原模板或白底未通过')
 if len(old.get('automaticCorrections',[]))!=1 or old['automaticCorrections'][0].get('slot')!=0:raise ValueError('原纠正记录不完整，未重置次数')
 return {'taskId':old['id'],'digest':digest(frozen(old)),'automaticCorrectionAlreadyUsed':True,'newToolImageMaximum':1,'referenceOrderChanged':True}

def inherit(task,get,save):
 p=task['request']['generatedColourVariant'].get('predecessor')
 if not p:return
 old=get(p['taskId'])
 if digest(frozen(old))!=p['digest']:raise ValueError('原颜色失败或模型回执改变')
 if task.get('targetPrimaryRevisionInherited'):
  if task.get('automaticCorrections')!=old.get('automaticCorrections'):raise ValueError('原自动纠正记录改变')
  return
 task['automaticCorrections']=copy.deepcopy(old['automaticCorrections']);task['attempts']=copy.deepcopy(old.get('attempts',[]))+[dict(copy.deepcopy(old['results'][0]),candidateRole='prior_reference_order_colour_failure')]
 task['targetAppearance']=copy.deepcopy(old.get('targetAppearance'))
 task['targetPrimaryRevisionInherited']={'sourceTaskId':old['id'],'oldTaskChanged':False,'referenceOrderChanged':True,'automaticRetriesReset':False,'newToolImageMaximum':1};save(task)

def prompt(recipe,appearance):
 import source_detail_contract as details
 v=recipe['generatedColourVariant'];details.assert_contract(appearance,[v['targetReferenceSha256']])
 text=('Create ONE finished square colour-variant artwork. IMAGE 1 is the ACTUAL SAME-PRODUCT TARGET COLOUR PHOTOGRAPH and the primary product/material input. '
 'Preserve that real garment ground, contrasting motifs, their relative lightness/chroma, knit structure and source-supported construction. '
 'IMAGE 2 is the checked MASTER ARTWORK: use its exact photo crop, people, composition, layout, paper/background, typography and allowed copy, while replacing ONLY the featured product material palette with image 1. '
 'Do not inherit the master cloth palette; its cream template-paper colour must never brighten the actual target garment. '
 'This is expressly authorised generative colour editing; exterior pixel identity is not claimed. '
 'Every repeated garment, all cropped fabric panels, circles and inset photos must show the same target ground AND motif colours. '
 'Retain the original model/person, skin, hair, hands, underlayers, trousers, background, negative openings, crop and design architecture of IMAGE 2. '
 'Do not invent closures, seams, pockets, trim, hidden views, claims, logos or watermarks. Keep texture and dimensional shading; do not flatten dark material or clip highlights. '
 'Actual source structure truth follows; do not replace patterned forearms with long plain cuffs.\n'
 '[PRODUCT STRUCTURE FROM ACTUAL SOURCES] '+json.dumps(v['sourceIdentity'],ensure_ascii=False)+'\n'
 '[ACTUAL TARGET PHOTO APPEARANCE] '+json.dumps(appearance['appearance'],ensure_ascii=False)+'\n'
 '[EXACT MASTER COPY] '+json.dumps(v['expectedCopy'],ensure_ascii=False)+'\n'
 'Render only these strings with IMAGE 2 typography, no additional text.\n'
 '[USER REQUEST] '+recipe['brief'])
 t=v.get('template')
 if t:
  if hashlib.sha256(t['prompt'].encode()).hexdigest()!=t['promptSha256']:raise ValueError('原模板完整原文已改变')
  text+='\nIMAGE 3 is the COMPLETE ORIGINAL TEMPLATE ARTWORK, layout/design only; product and exact copy above take priority over borrowed merchandise or claims.\n[COMPLETE ORIGINAL TEMPLATE PROMPT; LAYOUT ONLY]\n'+t['prompt']+'\n[/COMPLETE ORIGINAL TEMPLATE PROMPT]'
 return text

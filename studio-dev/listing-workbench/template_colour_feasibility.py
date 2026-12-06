"""Bind a real failed colour transfer to one genuinely new detail template."""
import hashlib,json
VERSION='colour-feasibility-detail-template-v1'
def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def failure(task_id,base,engine):
 task=engine.get(task_id);v=task.get('request',{}).get('generatedColourVariant')or{};rows=task.get('results')or[];slot=v.get('sourceResultIndex')
 if(task.get('productId')!=base.get('productId')or task.get('status')!='needs_revision'or task.get('pending')or len(rows)!=1
  or v.get('sourceTaskId')!=base['id']or type(slot)is not int or slot not in(1,2)
  or v.get('version')not in('source-grounded-colour-variant-v3','source-grounded-target-witness-v4','target-primary-colour-variant-v1')):raise ValueError('须绑定当前母版的明确细节颜色失败，不采用未知或其他图位')
 q=rows[0].get('review')or{};flags=('identityPreserved','sameProductVariant','materialPreserved','allGarmentInstancesRecoloured','protectedContentPreserved','sourceLayoutPreserved','textCorrect','templateFollowed','sourceStructureMatched','patternPlacementMatched')
 if q.get('blocking')is not True or not q.get('issues')or any(q.get(k)is not True for k in flags)or(q.get('targetColourMatched')is not False and q.get('sourceColourMatched')is not False):raise ValueError('旧模板图位不只有颜色可执行性失败')
 if v.get('sourceSha256')!=engine.asset(base['results'][slot]['image'])[1]:raise ValueError('原颜色失败不是当前实际母版字节')
 engine.assert_assets(task)
 return {'version':VERSION,'taskId':task['id'],'digest':digest(task),'slot':slot,'sourceSha256':v['sourceSha256'],'oldFailurePreserved':True,'qualityThresholdsChanged':False}

"""One unused deterministic size-chart correction, with a fresh full review."""
import copy,hashlib,io,time
from PIL import Image
from image_engine_suite_revision import digest,passed
POLICY='source-measurement-note-one-typeset-correction-v1'
def freeze(task,engine):
 from image_engine_gallery import master_results
 from shared_size_chart import table
 from size_chart_layouts import measurement_table_v1,measurement_table
 from size_measurement_notes import notes
 rows=task.get('results')or[];req=task.get('request')or{};chart=(req.get('apparelSuite')or{}).get('sizeChart')or{}
 if (task.get('status')!='needs_revision'or task.get('pending')or task.get('sizeNoteRecovery')
  or len(rows)!=7 or [r.get('index')for r in rows]!=list(range(7))
  or req.get('mode')!='suite'or req.get('count')!=7 or chart.get('style')!='measurement-table-v1'
  or req.get('preserveSourcePixels')or any(r.get('index')==6 for r in task.get('attempts',[]))
  or any(r.get('slot')==6 for r in task.get('automaticCorrections',[]))):raise ValueError('不属于尚有原一次纠正额度的完整七图尺码图')
 master_results(task,True)
 other_failures=[row for row in rows[:6] if not passed(row)]
 if other_failures:
  if (len(other_failures)>2 or any(other.get('shot',{}).get('apparelKind')!='ins'
      or other.get('review',{}).get('semanticReview',{}).get('blocking') is not False
      or {item.get('code') for item in other.get('compositionReview',{}).get('issues',[])}!={'GARMENT_TOO_SMALL'} for other in other_failures)):
   raise ValueError('前六图含其他无法单独保留的未通过项目')
 source_notes=notes(chart)
 row=rows[6];review=row.get('review')or{};issues=review.get('issues')or[]
 issue=issues[0].lower() if len(issues)==1 else ''
 missing_tolerance=('measurement'in issue and any(word in issue for word in ('missing','omitted'))
  and ('tolerance'in issue or 'manual measurement variation note'in issue))
 missing_both=len(source_notes)==2 and all(word in issue for word in ('omits','measurement tolerance','sleeve measurement points'))
 if (row.get('productionMethod')!='verified-size-data-typesetting'or row.get('automaticAttempt',1)!=1
  or review.get('blocking')is not True or review.get('identityPreserved')is not True
  or not (missing_tolerance or missing_both)
  or row.get('sizeLayout',{}).get('rendererVersion')!=1 or not source_notes
  or row.get('sizeDataSha256')!=hashlib.sha256(__import__('json').dumps(chart,sort_keys=True,ensure_ascii=False).encode()).hexdigest()):raise ValueError('仅可修复原来源说明丢失，不清除其他尺码问题')
 tab=table(chart);legacy={k:v for k,v in tab.items()if k!='measurementNotes'};old,_=measurement_table_v1(legacy)
 expected=Image.open(io.BytesIO(old)).resize((1600,1600),Image.Resampling.LANCZOS).convert('RGB');actual,sha=engine.asset(row['image'])
 if expected.tobytes()!=actual.convert('RGB').tobytes()or row.get('compositionReview',{}).get('sha256')!=sha:raise ValueError('原失败尺码图不是同一数据的原排版字节')
 new,layout=measurement_table(tab);engine.assert_assets(task);engine.require_codex()
 lifestyle=task.get('lifestyleSetReview') or {}
 expected_images=[{'index':item['index'],'image':item['image'],'providerJobId':item.get('providerJobId')}
                  for item in rows[:6] if item.get('shot',{}).get('apparelKind')=='ins']
 retained_lifestyle=(len(expected_images)==3 and lifestyle.get('actualImages')==expected_images
  and lifestyle.get('blocking') is False and not lifestyle.get('issues') and len(lifestyle.get('pairs',[]))==3
  and all(all(pair.get(key) is True for key in ('sceneDistinct','modelDistinct','presentationDistinct'))
          for pair in lifestyle['pairs']))
 return {'version':POLICY,'parentDigest':digest(task),'sourceChartDigest':digest(chart),'priorResultsDigest':digest(rows),
  'oldImageSha256':sha,'newNativeSha256':hashlib.sha256(new).hexdigest(),'measurementNotes':layout['measurementNotes'],
  'retainedLifestyleReviewDigest':digest(lifestyle) if retained_lifestyle else None,
  'originalQuota':1,'attemptsBefore':1,'attemptsAfter':2,'newImageModels':0,'newFullReviews':1,'originalFailuresAndCountsPreserved':True,'thresholdsChanged':False}
def resume(data,product,engine):
 if set(data)!={'productId','continueSizeMeasurementNotes'}or data['productId']!=product['id']:raise ValueError('尺码说明接续须绑定原商品')
 task=engine.get(data['continueSizeMeasurementNotes'])
 if task.get('productId')!=product['id']:raise ValueError('尺码任务不属于当前商品')
 if task.get('sizeNoteRecovery'):return task
 scope=freeze(task,engine);task['sizeNoteRecovery']=scope;task.update(status='queued',error=None);engine.save(task);engine.launch(task['id']);return engine.get(task['id'])
def execute(task,engine):
 from shared_size_chart import render_candidate,apply_layout
 scope=task['sizeNoteRecovery'];chart=task['request']['apparelSuite']['sizeChart']
 if scope.get('executionStarted')or digest(task['results'])!=scope['priorResultsDigest']or digest(chart)!=scope['sourceChartDigest']:raise ValueError('原尺码纠正已开始或证据改变，仅对账')
 scope['executionStarted']=True;engine.save(task)
 old=copy.deepcopy(task['results'][6]);old['candidateRole']='superseded_automatic_size_note_attempt';task.setdefault('attempts',[]).append(old)
 task.setdefault('automaticCorrections',[]).append({'slot':6,'reason':copy.deepcopy(old['review']),'maximumRetries':1,'newImageModels':0,'policy':POLICY})
 source,_=engine.asset(task['request']['references'][0]);row=render_candidate(chart,source,6,engine.cache)
 if engine.asset(row['raw'])[1]!=scope['newNativeSha256']:raise ValueError('新尺码排版与冻结的来源说明不同')
 shot=copy.deepcopy(old['shot']);apply_layout(shot,chart);shot['copy']+=scope['measurementNotes'];task['plan']['shots'][6]=copy.deepcopy(shot);row['shot']=shot;row['automaticAttempt']=2;task['results'][6]=row;task['status']='reviewing';engine.save(task)
 engine.review(task,row,task['request']['references'][0]);engine.save(task)
 if scope.get('retainedLifestyleReviewDigest')!=digest(task.get('lifestyleSetReview')):
  task['lifestyleSetReview']=__import__('consistent_lifestyle'if task['request'].get('lifestyleModelPolicy')=='same-model-distinct-scenes-v1'else'lifestyle_variety').review_set(task,engine.json_model);engine.save(task)
 task.update(status='completed'if all(passed(r)for r in task['results'])and task['lifestyleSetReview'].get('blocking')is False else'needs_revision',completed=time.time());engine.save(task)

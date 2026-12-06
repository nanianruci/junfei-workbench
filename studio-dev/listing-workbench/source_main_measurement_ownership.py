"""Omit a tiny reviewer-uncertain measurement island; photograph bytes stay fixed."""
import copy,hashlib,json,re,time,uuid
from contextlib import closing
import numpy as np,cv2
from PIL import Image
POLICY='source-main-uncertain-measurement-island-once-v1'


def isolated_point(review):
    issues = review.get('issues') or []
    if len(issues) != 1 or not isinstance(issues[0], str):
        return None
    match = re.fullmatch(
        r'An isolated counted-mask speck near source pixel \((\d+),\s*(\d+)\) '
        r'lies on the trouser area beside the cardigan hem\. '
        r'Its ownership as cardigan is not supported clearly enough to count it\.', issues[0])
    return tuple(map(int, match.groups())) if match else None

def region(review,size):
 issues=review.get('issues')or[]
 if len(issues)!=1 or not isinstance(issues[0],str)or not re.search('ownership.*cannot be verified',issues[0],re.I):raise ValueError('只处理单一精确区域的独立归属不确定结论')
 match=re.search(r'\((\d+)\s*[–-]\s*(\d+),\s*(\d+)\s*[–-]\s*(\d+)\)',issues[0])
 if not match:raise ValueError('原独立检查没有精确源图像素区间，不能猜选区')
 x0,x1,y0,y1=map(int,match.groups())
 if not(0<=x0<x1<size[0]and 0<=y0<y1<size[1]and(x1-x0+1)*(y1-y0+1)<=256):raise ValueError('不确定区域超出小片测量预算')
 return x0,y0,x1,y1

def eligible(base):
 import source_main_cutout as cutout
 req=base.get('request')or{};a=(base.get('sourceMainArtifacts')or{}).get('0')or{};review=(base.get('sourceMainMaskReviews')or{}).get('0')or{}
 bad={'maskOnlyTargetGarment','maskExcludesSkinShoesBagAndOtherClothes','selectedPixelsSupportedBySource'}
 return(base.get('status')=='failed'and req.get('sourceMainMeasurementHandoff')and 'sourceMainMeasurementOwnershipRecovery'not in req
  and req.get('sourceMainBackgroundPolicy')==cutout.POLICY and req.get('count')==7
  and not base.get('pending')and not base.get('results')and not base.get('attempts')and not base.get('automaticCorrections')
  and not a.get('geometry')and bool(a.get('files'))and bool(base.get('sourceMainMeasurementCandidate'))
  and all(review.get(k)is False for k in bad)and all(review.get(k)is True for k in cutout.FLAGS if k not in bad)
  and cutout.valid_box(review.get('garmentBox'))and len(base.get('plan',{}).get('shots',[]))==7)


def initial_eligible(base):
    import source_main_cutout as cutout
    request = base.get('request') or {}
    artifact = (base.get('sourceMainArtifacts') or {}).get('0') or {}
    review = (base.get('sourceMainMaskReviews') or {}).get('0') or {}
    selection = base.get('sourceMainInstanceSelection') or {}
    ownership = {'maskOnlyTargetGarment', 'maskExcludesSkinShoesBagAndOtherClothes', 'selectedPixelsSupportedBySource'}
    return (base.get('status') == 'failed' and request.get('sourceMainBackgroundPolicy') == cutout.POLICY
            and request.get('foregroundSelectionPolicy') == 'source-main-product-instance-selection-v1'
            and request.get('count') == 7 and request.get('fidelityPolicy', {}).get('garmentKind') == 'upper'
            and not any(request.get(key) for key in ('foregroundInstanceSelectionRecovery', 'foregroundInstanceExtraRecovery',
                'sourceMainMeasurementHandoff', 'sourceMainMeasurementOwnershipRecovery'))
            and not any(base.get(key) for key in ('pending', 'providerJobId', 'results', 'attempts', 'automaticCorrections'))
            and base.get('sourceMainProductionStarted') == {'0': True} and not artifact.get('geometry')
            and set(artifact.get('files', {})) == {'sourceMask', 'overlay', 'foregroundAlpha', 'whiteComposite'}
            and selection.get('accepted') is True and selection.get('verified') is True
            and len(base.get('plan', {}).get('shots', [])) == 7 and len(base.get('plannerProposal', {}).get('shots', [])) == 7
            and bool(base.get('sourceDetailContract')) and cutout.valid_box(review.get('garmentBox'))
            and all(review.get(key) is (key not in ownership) for key in cutout.FLAGS)
            and isolated_point(review) is not None)

def candidate(base,engine):
 a=base['sourceMainArtifacts']['0'];files=a['files']
 for key in ('sourceMask','overlay','foregroundAlpha','whiteComposite'):
  if engine.asset(files[key]['url'])[1]!=files[key]['sha256']:raise ValueError('原实际检查选区/白底证据变化')
 source,sha=engine.asset(a['sourceUrl']);mask,old_sha=engine.asset(files['sourceMask']['url']);mask=mask.convert('L')
 if sha!=a['sourceSha256']or mask.size!=source.size:raise ValueError('原真实源图摘要或选区尺寸变化')
 review=base['sourceMainMaskReviews']['0'];values=np.asarray(mask).copy();n,labels,stats,_=cv2.connectedComponentsWithStats((values>8).astype('uint8'))
 if initial_eligible(base):
  px,py=isolated_point(review)
  if not(0<=px<source.width and 0<=py<source.height)or not labels[py,px]:raise ValueError('原独立检查坐标未落在计数小片内')
  ids={int(labels[py,px])};x,y,w,h,area=map(int,stats[labels[py,px]])
  if w>16 or h>16:raise ValueError('测量点未指向独立微小分量')
  x0,y0,x1,y1=x,y,x+w-1,y+h-1
 else:
  x0,y0,x1,y1=region(review,source.size);ids=set(np.unique(labels[y0:y1+1,x0:x1+1]).tolist())-{0}
 if len(ids)!=1:raise ValueError('独立指出的小区间没有唯一断开的测量小片')
 label=ids.pop();x,y,w,h,area=map(int,stats[label]);maximum=min(256,int(values.size*.0001))
 if not(0<area<=maximum and x>=x0 and y>=y0 and x+w-1<=x1 and y+h-1<=y1):raise ValueError('不确定测量片与完整商品相连或超出独立指出的实际小区间')
 before=values.copy();values[labels==label]=0
 if (values>before).any()or int((values!=before).sum())!=area:raise ValueError('候选不是仅剔除该不确定测量分量')
 result=Image.fromarray(values);proof={'version':POLICY,'sourceTaskId':base['id'],'originalMaskSha256':old_sha,
  'sourceSha256':sha,'reviewSha256':hashlib.sha256(json.dumps(base['sourceMainMaskReviews']['0'],sort_keys=True).encode()).hexdigest(),
  'reviewerPixelBounds':[x0,y0,x1,y1],'excludedComponentBox':[x,y,w,h],'excludedUnverifiedMeasurementPixels':area,
  'maximumMeasurementPixels':maximum,'originalMaskPixelSha256':hashlib.sha256(before.tobytes()).hexdigest(),
  'candidateMaskPixelSha256':hashlib.sha256(values.tobytes()).hexdigest(),'photoPixelsEdited':0,
  'manualCoordinates':False,'sourceOfRegion':'original_bound_independent_main_review','measurementOwnershipApproved':False,
  'requiresFreshIndependentMainReview':True,'requiresCompleteOriginalFinalQA':True}
 if initial_eligible(base):proof.update(reviewerPixel=list(isolated_point(review)),boundsSource='connected_component_containing_independent_pixel')
 return result,proof

def start(data,product,engine):
 from image_engine_suite_revision import digest
 import source_detail_contract as details
 if set(data)!={'productId','sourceMainSelectionRecovery'}or data['productId']!=product['id']:raise ValueError('测量小片接续参数无效')
 scope=data['sourceMainSelectionRecovery']
 if set(scope) not in ({'sourceTaskId'},{'sourceTaskId','authorizedExtra'})or ('authorizedExtra'in scope and scope['authorizedExtra']is not True):raise ValueError('仅执行原测量小片处理，不接收坐标或蒙版')
 rid=hashlib.sha256((POLICY+':'+product['id']+':'+scope['sourceTaskId']).encode()).hexdigest()
 with engine.LOCK,closing(engine.db())as conn:
  row=conn.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
  if row:return json.loads(row[0])
  base=engine.get(scope['sourceTaskId'])
  initial=set(scope)=={'sourceTaskId'}
  if base.get('productId')!=product['id']or not(initial_eligible(base)if initial else eligible(base)):raise ValueError('原测量归属失败、真实白底完整性或单次范围不符')
  engine.require_codex();engine.assert_assets(base);details.assert_contract(base['sourceDetailContract'],base['request']['referenceSha256']);_,proof=candidate(base,engine)
  req=copy.deepcopy(base['request']);req['sourceMainMeasurementOwnershipRecovery']={'version':POLICY,'sourceTaskId':base['id'],'baseDigest':digest(base),
   'candidateMaskPixelSha256':proof['candidateMaskPixelSha256'],'maximumAdditionalMainMaskReviews':1,'newImageGenerationCalls':0,
   'newSourceAnalyses':0,'newSuitePlanningCalls':0,'photoBytesMustStayUnchanged':True,'originalFailuresAndCountsPreserved':True,'qualityThresholdsChanged':False,'explicitUserAuthorization':not initial}
  if initial:req['reusedPlan']={'proposal':copy.deepcopy(base['plannerProposal']),'sourceDetailContract':copy.deepcopy(base['sourceDetailContract']),
    'parentTaskId':base['id'],'reason':POLICY}
  omitted={'id','requestId','signature','request','status','error','created','updated','completed','leaseUntil','sourceMainProductionStarted',
   'sourceMainArtifacts','sourceMainMaskReviews','sourceMainMaskReviewContextVersion'}
  task={k:copy.deepcopy(v)for k,v in base.items()if k not in omitted};task.setdefault('sourceMainMeasurementHistory',[]).append({'sourceTaskId':base['id'],'artifacts':copy.deepcopy(base['sourceMainArtifacts']),'reviews':copy.deepcopy(base['sourceMainMaskReviews']),'error':base['error']})
  task.update(id=uuid.uuid4().hex,requestId=rid,signature=digest(req),request=req,status='queued',created=time.time());engine.save(task)
 engine.launch(task['id']);return engine.get(task['id'])

def select(task,source,kind,engine):
 from image_engine_suite_revision import digest
 scope=task['request']['sourceMainMeasurementOwnershipRecovery'];base=engine.get(scope['sourceTaskId'])
 if not(eligible(base)if scope.get('explicitUserAuthorization',True) else initial_eligible(base))or digest(base)!=scope['baseDigest']or kind!=base['request']['fidelityPolicy']['garmentKind']:raise ValueError('原不确定测量失败证据变化')
 mask,proof=candidate(base,engine)
 if proof['candidateMaskPixelSha256']!=scope['candidateMaskPixelSha256']:raise ValueError('原自动候选变化')
 task['sourceMainMeasurementExclusion']=proof;engine.save(task);return mask,proof

def assert_foreground_unchanged(task,files,engine):
 scope=task['request']['sourceMainMeasurementOwnershipRecovery'];base=engine.get(scope['sourceTaskId']);original=base['sourceMainArtifacts']['0']['files']
 for key in ('foregroundAlpha','whiteComposite'):
  if files[key]['sha256']!=original[key]['sha256']:raise ValueError('测量小片处理改变了实际前景/白底照片，停止；不能借测量修商品图')

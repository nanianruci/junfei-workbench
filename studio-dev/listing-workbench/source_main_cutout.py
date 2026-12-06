"""Explicit, audited original-RGB foreground on white; no garment generation."""
import copy,hashlib,json,math
from contextlib import closing
from pathlib import Path
import cv2,numpy as np
from PIL import Image
import app_paths

POLICY='source-foreground-to-white-v1'
CERTIFICATE='verified-source-foreground-main-measurement-v1'
BRIEF_POLICY='source-foreground-white-main-context-v1'
FLAGS=('targetCategoryCorrect','maskOnlyTargetGarment','maskExcludesBackground',
 'maskExcludesSkinShoesBagAndOtherClothes','selectedPixelsSupportedBySource',
 'completeVisibleGarmentRetained','whiteBackgroundCorrect','sourceForegroundPreserved',
 'backgroundRemovedCleanly','garmentBoxCoversVisibleGarment')

def valid_box(box):
 return(isinstance(box,list)and len(box)==4 and all(type(v)in(int,float)and math.isfinite(v)and 0<=v<=1 for v in box)
        and box[0]<box[2]and box[1]<box[3])

def verified(value,*,target_scope=None):
 return(isinstance(value,dict)and all(value.get(k)is True for k in FLAGS)and value.get('issues')==[]
        and isinstance(value.get('observations'),str)and bool(value['observations'].strip())and valid_box(value.get('garmentBox'))
        and (not target_scope or value.get('setTopAndTrousersBoxComplete')is True))

def freeze_request(data,recipe,product_id,engine):
 if data.get('sourceMainBackgroundPolicy')!=POLICY:raise ValueError('未知原片白底制作策略')
 framing=(data.get('apparelSuite')or{}).get('sourceMainFramingPolicy')
 if framing is not None:
  from foreground_native_frame import VERSION as native_frame,COMPLIANCE_VERSION
  commercial_frame=__import__('commercial_garment_photo_frame').VERSION
  commercial_foreground=__import__('commercial_foreground_photo').VERSION
  if framing not in(native_frame,COMPLIANCE_VERSION,commercial_frame,commercial_foreground):raise ValueError('未知原片前景取景策略')
  if framing in(commercial_frame,commercial_foreground) and (recipe.get('count')!=1 or recipe.get('fidelityPolicy',{}).get('garmentKind')!='upper'):
   raise ValueError('新原片取景仅用于真实上衣的单白底主图')
  if framing==commercial_foreground:
   variant=recipe.get('sourceVariant')or{}
   if(variant.get('productId')!=product_id or variant.get('referenceType')!='supplier_product_image'or not variant.get('children')
      or variant.get('sourceUpload')!=recipe['references'][0]or variant.get('sourceSha256')!=recipe['referenceSha256'][0]):
    raise ValueError('新原片前景须先绑定当前真实供应商颜色及原子SKU，不接受未关联照片')
  if framing in(COMPLIANCE_VERSION,commercial_frame,commercial_foreground):
   authorization=__import__('commercial_image_review').authorization(product_id)
   if not authorization:raise ValueError('商用原片排版须有当前商品的实际用户质检授权')
   recipe['sourceMainFramingPolicyAuthorization']=copy.deepcopy(authorization)
 if(recipe.get('mode')!='suite'or recipe.get('mainProductionPolicy')!='original-source-main-v1'
    or recipe.get('apparelSuite',{}).get('counts',{}).get('white')!=1 or recipe.get('preserveSourcePixels')
    or recipe.get('sourceDetailPolicy')!='source-grounded-details-v1'or not recipe.get('fidelityPolicy')):
  raise ValueError('自动原片白底仅用于有真实原图契约且恰好一个白底位的新服装套图')
 reuse=__import__('size_plan_wire').validated_reuse(data,recipe,engine)if data.get('reusePlanTaskId')else None
 rejection=(data.get('apparelSuite')or{}).get('amazonMainRejectionRepair')
 if rejection is not None:
  from amazon_main_rejection_repair import freeze
  recipe['amazonMainRejectionRepair']=freeze(rejection,recipe,product_id,engine)
 if any(k in data for k in('maskFile','mask','sourceMask','sourceLayerOverrides','sourceMainRecovery','sourceMainContextRecovery',
                            'sourceMainSelectionRecovery','sourceMainPlanContextRecovery','automaticMainFramingRecovery','authorizedExtraCorrection','confirmedSourceAnalysisRetry',
                            'reuseGeneratedTaskId','reusePlateTaskId')):
  raise ValueError('自动原片白底不接受手工选区或借新模式重新接续旧失败')
 with closing(engine.db())as conn:
  for(raw,)in conn.execute('SELECT body FROM tasks'):
   old=json.loads(raw);req=old.get('request')or{}
   if old.get('requestId')==data.get('requestId'):
    if old.get('productId')!=product_id or req.get('sourceMainBackgroundPolicy')!=POLICY:raise ValueError('原请求不是此原片白底策略，不改变旧输入')
    continue
   if(old.get('productId')==product_id and req.get('mode')=='suite'and req.get('apparelSuite',{}).get('counts',{}).get('white',0)
      and req.get('referenceSha256',[])[:1]==recipe.get('referenceSha256',[])[:1]):
    if reuse and old.get('id')==reuse:continue
    if rejection is not None and old.get('id')==recipe['amazonMainRejectionRepair']['sourceTaskId']:continue
    raise ValueError('同原图已有主图任务，沿原任务对账；不能换白底方式重置调用次数')
 recipe.update(sourceMainBackgroundPolicy=POLICY,sourceMainBriefPolicy=BRIEF_POLICY,foregroundSelectionPolicy=__import__('source_main_instance_selection').POLICY,sourceMainSelectionPurpose=__import__('source_main_measurement_purpose').POLICY)
 if framing is not None:recipe['sourceMainFramingPolicy']=framing

def opaque_core(mask):
 return cv2.erode((np.asarray(mask.convert('L'))>240).astype('uint8'),np.ones((3,3),'uint8'))>0

def locked_alpha(raw,mask):
 a=np.asarray(raw,dtype='float64')
 if a.shape!=(mask.height,mask.width)or not np.isfinite(a).all()or a.min()<0 or a.max()>1:raise ValueError('原片前景alpha无效')
 a=np.rint(a*255).astype('uint8');a[opaque_core(mask)]=255
 return Image.fromarray(a)

def white_composite(source,alpha):
 if source.size!=alpha.size:raise ValueError('原片与前景alpha尺寸不符')
 rgb=np.asarray(source.convert('RGB'));a=np.asarray(alpha.convert('L'),dtype='float64')[:,:,None]/255
 return Image.fromarray(np.rint(rgb*a+255*(1-a)).clip(0,255).astype('uint8'))

def file_sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def matte_evidence(source,mask,worker,policy):
 path=Path(worker['receiptPath']).resolve();root=(app_paths.DATA/'foreground-matting').resolve()
 if not path.is_relative_to(root):raise ValueError('抠像回执不属于当前账号')
 raw=json.loads(path.read_text('utf8'));alpha_path=path.parent/'alpha.npy'
 if file_sha(alpha_path)!=raw['files']['alpha.npy']['sha256']:raise ValueError('抠像alpha原件哈希不符')
 raw_alpha=np.load(alpha_path,allow_pickle=False).astype('float64');alpha=locked_alpha(raw_alpha,mask)
 return alpha,{'policy':POLICY,'workerPolicy':copy.deepcopy(policy),'receiptPath':str(path),'receiptSha256':file_sha(path),
               'alphaFloatSha256':file_sha(alpha_path),'garmentCorePixels':int(opaque_core(mask).sum()),
               'sourceRgbSha256':hashlib.sha256(source.convert('RGB').tobytes()).hexdigest(),'garmentCoreRgbPreserved':True}

def verify_matte(record,engine,source,mask):
 if record.get('foregroundMeasurementCoreCorrection'):
  mask=__import__('foreground_measurement_core').protection_mask(record,engine,source,mask)
 proof=record.get('backgroundMatte')or{};policy=proof.get('workerPolicy')or{}
 if(proof.get('policy')!=POLICY or policy.get('version')!='original-foreground-birefnet-matting-v1'
    or set(policy)!={'version','workerSha256','weightSha256','device','size','threads'}):raise ValueError('白底前景来源策略无效')
 pixel_hash=hashlib.sha256(source.convert('RGBA').tobytes()+str(source.size).encode()).hexdigest()
 key=hashlib.sha256(json.dumps({'source':pixel_hash,'identity':policy},sort_keys=True).encode()).hexdigest()
 folder=(app_paths.DATA/'foreground-matting'/key).resolve();path=Path(proof.get('receiptPath','')).resolve()
 if not path.is_relative_to(folder)or path.name!='receipt.json':raise ValueError('白底前景回执不属于此账号此原片')
 completed=json.loads((folder/'completed.json').read_text('utf8'))
 if path.parent!=folder/completed['directory']or file_sha(path)!=completed['receiptSha256']or file_sha(path)!=proof.get('receiptSha256'):raise ValueError('原片抠像缓存完成回执不符')
 raw=json.loads(path.read_text('utf8'));source_rgb=hashlib.sha256(source.convert('RGB').tobytes()).hexdigest()
 if(raw.get('sourceRgbSha256')!=source_rgb or proof.get('sourceRgbSha256')!=source_rgb or raw.get('sourceSize')!=list(source.size)
    or raw.get('sourceRgbPreserved')is not True or raw.get('workerSha256')!=policy['workerSha256']or raw.get('weightSha256')!=policy['weightSha256']):raise ValueError('抠像源RGB、尺寸或固定模型不符')
 alpha_path=path.parent/'alpha.npy'
 if file_sha(alpha_path)!=proof.get('alphaFloatSha256')or file_sha(alpha_path)!=raw['files']['alpha.npy']['sha256']:raise ValueError('原始前景alpha已变化')
 expected_alpha=locked_alpha(np.load(alpha_path,allow_pickle=False),mask);alpha,alpha_sha=engine.asset(record['foregroundAlphaUrl'])
 if proof.get('edgeCleanup'):
  from source_main_matte_edge import replay
  expected_alpha=replay(record,engine,source,mask,expected_alpha)
 if(alpha_sha!=record['foregroundAlphaSha256']or alpha.convert('L').tobytes()!=expected_alpha.tobytes()
    or proof.get('garmentCorePixels')!=int(opaque_core(mask).sum())or proof.get('garmentCoreRgbPreserved')is not True):raise ValueError('前景alpha不是固定抠像和原衣料核心保护的精确结果')
 white=white_composite(source,expected_alpha);saved,saved_sha=engine.asset(record['whiteCompositeUrl'])
 if saved_sha!=record['whiteCompositeSha256']or white.tobytes()!=saved.convert('RGB').tobytes():raise ValueError('白底图不是原RGB与已核实前景alpha的精确合成')
 if record['geometry'].get('independentGarmentBox')!=record['response']['garmentBox']:raise ValueError('取景范围未绑定独立原图核实')
 core=opaque_core(mask)
 if not np.array_equal(np.asarray(white)[core],np.asarray(source.convert('RGB'))[core]):raise ValueError('衣料核心RGB发生变化')
 return white

def framed(image,mask,box,policy=None):
 if policy is not None:
  from foreground_native_frame import VERSION,COMPLIANCE_VERSION,frame
  if policy not in (VERSION,COMPLIANCE_VERSION):raise ValueError('未知原片前景取景策略')
  return frame(image,mask,box,compliance=True)if policy==COMPLIANCE_VERSION else frame(image,mask,box)
 if image.width==image.height:
  from image_main_framing import frame
  return frame(image,mask,box,margin_ratio=.03)
 from source_main_rectangular import frame
 return frame(image,mask,box)

def produce(task,shot,source_url,engine):
 import foreground_matting,image_fidelity,garment_auto,source_main_geometry,source_main_measurement as measured,image_engine_source_main as main
 if task['request'].get('sourceMainFramingPolicy')==__import__('commercial_foreground_photo').VERSION:
  index=str(shot['index'])
  if task.setdefault('sourceMainProductionStarted',{}).get(index):raise ValueError('原片前景已有意图，仅查询原任务')
  task['sourceMainProductionStarted'][index]=True;engine.save(task)
  return __import__('commercial_foreground_photo').produce(task,shot,source_url,engine)
 if task['request'].get('sourceMainFramingPolicy')==__import__('commercial_garment_photo_frame').VERSION:
  index=str(shot['index'])
  if task.setdefault('sourceMainProductionStarted',{}).get(index):raise ValueError('原片自动取景已有意图，只核对原任务')
  task['sourceMainProductionStarted'][index]=True;engine.save(task)
  return __import__('commercial_garment_photo_frame').produce(task,shot,source_url,engine)
 if task['request'].get('foregroundMaskContextRecovery'):
  return __import__('source_main_foreground_context').produce(task,shot,source_url,engine)
 if task['request'].get('sourceMainMatteEdgeRecovery'):
  return __import__('source_main_matte_edge').produce(task,shot,source_url,engine)
 index=str(shot['index'])
 if task.setdefault('sourceMainProductionStarted',{}).get(index):raise ValueError('原片白底已有制作或核实意图，未知调用不重试')
 task['sourceMainProductionStarted'][index]=True;task.setdefault('sourceMainPlanningHistory',[]).append({'slot':shot['index'],'before':copy.deepcopy(shot),'reason':POLICY})
 adapted=main.source_shot(shot);adapted.update(scene='Automatically remove only the source photographic background with the pinned local foreground matte, retaining original garment/person/styling RGB. Place that actual foreground on neutral white, with complete visible garment, source pose, actual structure and safe uniform framing. No new product, pose, lighting, sharpening or missing details are invented.',sourceMainBackgroundPolicy=POLICY)
 if task['request'].get('sourceMainFramingPolicy'):
  if task['request']['sourceMainFramingPolicy']==__import__('foreground_native_frame').COMPLIANCE_VERSION:
   adapted['camera']='Actual source camera and pose; complete-garment commercial native framing with minimal surrounding margin and exact uniform scale. Expand source context only as needed to fit the native size limits; no garment pixels are cropped away, stretched or invented.'
  else:adapted['camera']='Actual source camera and pose; automatic complete-garment native portrait or landscape framing with unchanged three-percent source safety margin and exact uniform scale. Natural crop may exclude unrelated styling items; no garment edge or unseen body part may be invented.'
 shot.clear();shot.update(adapted);task['plan']['shots'][shot['index']]=shot;engine.save(task)
 original,sha=engine.asset(source_url);kind=task['request']['fidelityPolicy']['garmentKind']
 if task['request'].get('sourceCoreEvidenceRecovery'):
  mask,selection=__import__('source_core_evidence_recovery').select(task,original,kind,engine)
 elif task['request'].get('foregroundSelectionPolicy'):
  mask,selection=__import__('source_main_instance_selection').select(task,original,kind,engine)
 else:mask,selection=image_fidelity.selection(original,kind)
 return render_source(task,shot,source_url,engine,original,sha,kind,mask,selection)


def render_source(task,shot,source_url,engine,original,sha,kind,mask,selection):
 import foreground_matting,garment_auto,source_main_geometry
 index=str(shot['index'])
 with garment_auto.LOCK:
  human=garment_auto.human_parser().predict(original);cloth=garment_auto.parser().predict(original)
  models={'human':copy.deepcopy(garment_auto.human_parser().manifest),'cloth':copy.deepcopy(getattr(garment_auto.parser(),'manifest',{}))}
 mask,noise=source_main_geometry.remove_proven_noise(mask,human,cloth,kind)
 policy=foreground_matting.identity();_,_,worker=foreground_matting.matte(original);alpha,matte=matte_evidence(original,mask,worker,policy);white=white_composite(original,alpha)
 overlay=original.convert('RGB').copy();overlay.paste(Image.new('RGB',original.size,(255,20,120)),mask=mask.point(lambda v:round(v*.38)))
 files={k:engine.cache(v)for k,v in [('sourceMask',mask),('overlay',overlay),('foregroundAlpha',alpha),('whiteComposite',white)]}
 if task['request'].get('sourceMainMeasurementOwnershipRecovery'):
  __import__('source_main_measurement_ownership').assert_foreground_unchanged(task,files,engine)
 task.setdefault('sourceMainArtifacts',{})[index]={'sourceUrl':source_url,'sourceSha256':sha,'kind':kind,'files':files,'backgroundMatte':matte,'selection':selection,'noise':noise,'models':models};engine.save(task)
 task['sourceMainMaskReviewContextVersion']=__import__('source_main_foreground_context').POLICY;engine.save(task)
 context=__import__('source_main_foreground_context');target_scope=context.target_scope(task)
 if target_scope:task['sourceMainArtifacts'][index]['targetGarmentScope']=target_scope;engine.save(task)
 response=engine.json_model(context.instruction(target_scope),{'kind':kind,'sourceSha256':sha,'sourceSize':list(original.size),'backgroundPolicy':POLICY,'modelIdentity':policy,'independentSemanticNoiseEvidence':noise,'reviewContextPolicy':task['sourceMainMaskReviewContextVersion'],'measurementMaskPurpose':'conservative countable garment pixels; not the whole foreground-removal alpha',**({'actualSoldGarmentScope':target_scope}if target_scope else{})},[source_url,files['sourceMask']['url'],files['overlay']['url'],files['foregroundAlpha']['url'],files['whiteComposite']['url']],'independent_source_foreground_white_main_verification')
 task.setdefault('sourceMainMaskReviews',{})[index]=response;engine.save(task)
 if not verified(response,target_scope=target_scope):raise ValueError('原片前景/衣料/白底独立核实未通过：'+'; '.join(response.get('issues')or['缺少明确核实结论或完整两件套取景核实']))
 return finish(task,shot,source_url,mask,white,response,engine)


def finish(task,shot,source_url,mask,white,response,engine):
 import image_engine_source_main as main,source_main_measurement as measured
 target_scope=__import__('source_main_foreground_context').target_scope(task)
 if target_scope and not verified(response,target_scope=target_scope):raise ValueError('两件套原片尚无上衣与裤装共同完整取景的实际核实')
 index=str(shot['index'])
 artifact=task['sourceMainArtifacts'][index]
 sha,kind,files=artifact['sourceSha256'],artifact['kind'],artifact['files']
 models,noise,matte=artifact['models'],artifact['noise'],artifact['backgroundMatte']
 framing=task['request'].get('sourceMainFramingPolicy')
 if task.get('foregroundMainComplianceFrameRecovery'):
  from foreground_native_frame import COMPLIANCE_VERSION
  framing=COMPLIANCE_VERSION
 output,geometry=framed(white,mask,response['garmentBox'],framing);box=geometry['sourceBox'];mapped=Image.fromarray((opaque_core(mask)*255).astype('uint8')).crop(tuple(box)).resize(output.size,Image.Resampling.NEAREST)
 files.update(image=engine.cache(output),mappedMask=engine.cache(mapped));task['sourceMainArtifacts'][index].update(files=files,geometry=geometry);engine.save(task)
 record={'version':CERTIFICATE,'taskId':task['id'],'kind':kind,'sourceUrl':source_url,'sourceSha256':sha,'sourceMaskUrl':files['sourceMask']['url'],'sourceMaskSha256':files['sourceMask']['sha256'],'mappedMaskUrl':files['mappedMask']['url'],'mappedMaskSha256':files['mappedMask']['sha256'],'imageUrl':files['image']['url'],'imageSha256':files['image']['sha256'],'geometry':geometry,'models':models,'noiseEvidence':noise,'response':response,'backgroundMatte':matte,'foregroundAlphaUrl':files['foregroundAlpha']['url'],'foregroundAlphaSha256':files['foregroundAlpha']['sha256'],'whiteCompositeUrl':files['whiteComposite']['url'],'whiteCompositeSha256':files['whiteComposite']['sha256'],'reviewContextPolicy':task['sourceMainMaskReviewContextVersion']}
 if task.get('foregroundMeasurementCoreCorrection'):
  record['foregroundMeasurementCoreCorrection']=copy.deepcopy(task['foregroundMeasurementCoreCorrection']['certificate'])
 certificate=measured.register(record,engine)
 return {'index':shot['index'],'image':files['image']['url'],'raw':source_url,'rawSha256':sha,'sourceSha256':sha,'references':[source_url],'width':output.width,'height':output.height,'aspectValid':True,'shot':copy.deepcopy(shot),'productionMethod':main.VERSION,'sourcePixelMainProof':certificate,'sourceMainTaskId':task['id'],'providerJobId':None,'pixelGeometry':geometry,'sourceMainBackgroundPolicy':POLICY,'automaticMainFraming':{'version':POLICY,'applied':True,'geometry':geometry,'modelGenerationCalls':0},'warnings':['自动前景白底合成保留原片姿态、造型与真实清晰度；等比放大不增加商品细节。'],'humanReviewed':False}

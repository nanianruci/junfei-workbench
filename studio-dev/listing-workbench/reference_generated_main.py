"""Explicit per-colour model photograph. Never an implicit source-pixel fallback."""
import copy,json
from contextlib import closing
POLICY='explicit-reference-generated-colour-main-v1'
def freeze(grant,recipe,product,engine,request_id):
 import variant_colours,image_engine_gallery
 if (not isinstance(grant,dict)or set(grant)!={'confirmed','colour','maximumGenerations','userInstruction'}
  or grant.get('confirmed')is not True or type(grant.get('maximumGenerations'))is not int or grant['maximumGenerations']!=2
  or not isinstance(grant.get('userInstruction'),str)or not 10<=len(grant['userInstruction'])<=2000):raise ValueError('生成式主图须逐颜色明确授权、最多初次加一次自动纠正，不能暗中替代原片模式')
 suite=recipe.get('apparelSuite')or{};counts=suite.get('counts')or{}
 full=False
 if recipe.get('referenceMainSuiteRecovery'):
  import reference_main_suite_recovery as recovery
  recovery.verify_scope(recipe,product,engine)
  full=recipe.get('count')==7 and counts==recovery.COUNTS
 single=recipe.get('count')==1 and type(counts.get('white'))is int and counts.get('white')==1 and not any(v for k,v in counts.items()if k!='white')and recipe.get('noText')is True
 if(recipe.get('mode')!='suite'or not(single or full) or recipe.get('preserveSourcePixels')
  or recipe.get('sourceDetailPolicy')!='source-grounded-details-v1'or recipe.get('sourceMainBackgroundPolicy')
  or not recipe.get('nativeMainFraming')or not recipe.get('fidelityPolicy')):raise ValueError('仅有真实原图契约、完整质检和自动取景的单张无字白底主图可明确选择生成式路线')
 groups=variant_colours.catalog(product);key=variant_colours.resolve(groups,grant['colour'])
 if key not in groups or not groups[key].get('ready'):raise ValueError('实际颜色、供应商或真实子SKU不完整')
 hashes=recipe.get('referenceSha256')or[]
 if not hashes or hashes[0]not in image_engine_gallery.source_hash(product,key,groups):raise ValueError('主参考不属于当前实际目标颜色，不以母版换色冒充真实颜色')
 if recipe.get('sourceVariant')or recipe.get('generatedColourVariant'):raise ValueError('真实同色主图不得混入换色或生成变体路由')
 scope={'version':POLICY,'colourKey':key,'sourceReferenceSha256':copy.deepcopy(hashes),'confirmed':True,'maximumGenerations':2,
  'userInstruction':grant['userInstruction'],'sourcePixelsPreserved':False,'actualModelOutputRequired':True,'originalQualityThresholdsUnchanged':True}
 with closing(engine.db())as db:
  for(raw,)in db.execute('SELECT body FROM tasks'):
   old=json.loads(raw);prior=old.get('request',{}).get('referenceGeneratedMain')or{}
   if old.get('productId')!=product['id']or prior.get('colourKey')!=key:continue
   if old.get('requestId')!=request_id:raise ValueError('此商品颜色已存在唯一生成式主图意图，只能对账原任务，不清次数重发')
   if prior!=scope:raise ValueError('原明确授权、同色原图或次数发生变化，不改历史意图')
 return scope
def verify(req,result,colour):
 scope=req.get('referenceGeneratedMain')or{}
 attempt=result.get('automaticAttempt',1)
 allowed=type(attempt)is int and attempt in(1,2)
 if type(attempt)is int and attempt in(3,4,5):
  import image_engine
  from image_engine_suite_revision import digest
  extra=req.get('authorizedExtraCorrection')or{}
  if(extra.get('version')=='explicit-one-extra-single-colour-main-v1'and extra.get('confirmed')is True
     and extra.get('maximumTotalAttempts')==attempt and extra.get('additionalImageSubmissions')==1
     and extra.get('furtherAutomaticCorrectionAllowed')is False and extra.get('qualityThresholdsChanged')is False
     and result.get('explicitUserAuthorizedExtraAttempt')is True and extra.get('sourceTaskId')):
   base=image_engine.get(extra['sourceTaskId']);rows=base.get('results',[]);prior=base.get('attempts',[])
   allowed=(digest(base)==extra.get('baseDigest')and base.get('status')=='needs_revision'
     and len(rows)==1 and len(prior)==attempt-2 and rows[0].get('automaticAttempt')==attempt-1
     and [x.get('automaticAttempt',1)for x in prior]==list(range(1,attempt-1))and len(base.get('automaticCorrections',[]))==1
     and base['request'].get('referenceGeneratedMain')==scope
     and base['request'].get('referenceSha256')==req.get('referenceSha256')
     and result.get('derivedFromFailedProviderJobId')==rows[0].get('providerJobId')
     and result.get('references')==rows[0].get('references')+([rows[0]['image']]if attempt==5 else[]))
   if allowed and attempt>=4:
    allowed=(base.get('extraCorrectionAudit',{}).get('totalMainAttempts')==attempt-1
      and [x.get('attempt')for x in base.get('sourceGenerationLedger',[])]==list(range(1,attempt)))
    if allowed and attempt==5:
     allowed=(bool(base['request'].get('correctedMainContext'))
       and base.get('correctedMainContextAudit',{}).get('oldFailuresAndFourGenerationsPreserved')is True
       and extra.get('repairBaseUrl')==rows[0].get('image')
       and image_engine.asset(rows[0]['image'])[1]==extra.get('repairBaseSha256'))
    if allowed:verify(base['request'],rows[0],colour)
 if(req.get('mainProductionPolicy')!=POLICY or scope.get('version')!=POLICY or scope.get('confirmed')is not True
  or scope.get('colourKey')!=colour or scope.get('sourceReferenceSha256')!=req.get('referenceSha256')
  or scope.get('maximumGenerations')!=2 or scope.get('sourcePixelsPreserved')is not False
  or not result.get('providerJobId')or result.get('productionMethod')=='verified-source-pixel-main-v1'
  or not allowed):
  raise ValueError('生成式主图授权、真实同色来源、提供方或两次上限不符')
 return {'mainProductionPolicy':POLICY,'sourcePixelsPreserved':False,'originType':'codex_reference_generated_main','generationDisclosure':'Model-generated from verified same-colour supplier photographs; not a source-pixel derivative.'}

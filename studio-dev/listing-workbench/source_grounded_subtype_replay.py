"""One source-subtype repair after a proven pre-QA local point-constraint failure."""
import copy,hashlib,json,re
from pathlib import Path
import numpy as np
from PIL import Image
import automatic_garment_selection as selection
import grounded_garment_subtype as grounding
VERSION='grounded-target-subtype-saved-plan-replay-v1'
ERROR='No native SAM2 proposal satisfies every grounded point; not forcing pixels'

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def unresolved(row):return row.get('status')=='interrupted'or any(v.get('status')in('pending','unknown')for v in row.get('modelIntents',[]))

def freeze(row,get,data_root):
 audit=row.get('nativeSelectionReplay')or{}
 if(row.get('kind')!='selection'or row.get('garmentKind')!='upper'or row.get('status')!='failed'or row.get('groundedSubtypeReplay')or unresolved(row)
  or row.get('modelCalls')or row.get('modelIntents')or row.get('result')or row.get('failureReceipt')
  or audit.get('version')!='native-instance-last-plan-replay-v1'or audit.get('status')!='local_evidence_started'
  or row.get('error')!='Local model worker failed; see saved worker.log'or not re.fullmatch('[a-f0-9]{32}',str(row.get('id','')))):
  raise ValueError('仅接续已证实的原生约束提交前失败，不重评原语义失败或未知任务')
 original=get(audit['parentTaskId']);failed=original.get('failureReceipt')or{};entries=failed.get('attempts')or[]
 if(original.get('status')!='failed'or original.get('nativeSelectionReplay')or unresolved(original)or len(entries)!=3 or original.get('garmentKind')!='upper'
  or any(original.get(k)!=row.get(k)for k in('productId','productName','inputs','assetSha256','visionIdentity'))
  or any(v.get('state')!='rejected'or not v.get('plan')or not v.get('quality')or not v.get('independentReview')for v in entries)):
  raise ValueError('原三份计划、商品或自有模型身份没有完整绑定')
 root=Path(data_root).resolve();base=root/'native-selection-replay'/row['id'];proofs=list(base.glob('native/sl1/*/receipt.json'))
 if len(proofs)!=1:raise ValueError('原生失败回执缺失或不唯一')
 manifest=proofs[0];cache=json.loads(manifest.read_text('utf-8'));binding=cache.get('binding')or{}
 if(cache.get('recordSha256')!=digest({k:v for k,v in cache.items()if k!='recordSha256'})or cache.get('state')!='failed'or cache.get('error')!=row['error']):raise ValueError('原生失败签名改变')
 params_file=manifest.with_name('params.json');params=json.loads(params_file.read_text('utf-8'));source_file=manifest.with_name('source.png');source=Image.open(source_file).convert('RGBA')
 if(params.get('manualPointsAdded')is not False or params.get('sourceFileSha256')!=hashlib.sha256(source_file.read_bytes()).hexdigest()
  or hashlib.sha256(source.tobytes()).hexdigest()!=failed.get('sourcePixelSha256')or params.get('sourcePixelSha256')!=failed['sourcePixelSha256']
  or binding.get('sourcePixelSha256')!=failed['sourcePixelSha256']or binding.get('sourceSize')!=list(source.size)
  or any(params.get(k)!=binding.get(k)for k in('foreground','background','role'))):raise ValueError('原生失败不是原始同图像素与机器点')
 if not manifest.with_name('worker.log').read_text('utf-8').rstrip().endswith('ValueError: '+ERROR):raise ValueError('不是已证实的本地全点约束失败')
 output=Path(cache['outputDirectory']).resolve();output.relative_to(manifest.parent.resolve())
 proposals=output/'proposals.npz'
 with np.load(proposals,allow_pickle=False)as archive:values=archive['logits'];scores=archive['scores']
 if(values.ndim!=3 or len(values)!=4 or values.shape[1:]!=(source.height,source.width)or len(scores)!=4 or not np.isfinite(values).all()or not np.isfinite(scores).all()):raise ValueError('原生失败候选不完整')
 valid=[i for i,a in enumerate(values)if all(a[int(y),int(x)]>0 for x,y in params['foreground'])and all(a[int(y),int(x)]<=0 for x,y in params['background'])]
 if valid:raise ValueError('原生已有满足约束候选，不能声明需要此修复')
 original_run=Path(failed['runPath']).resolve();original_run.relative_to((root/'automatic-garment-selection').resolve())
 if selection._pixels(Image.open(original_run/'source.png'),'RGBA')!=failed['sourcePixelSha256']:raise ValueError('原源图缓存变化')
 with np.load(original_run/'local-labels.npz',allow_pickle=False)as labels:cloth=labels['cloth'];human=labels['human']
 choices=[]
 for entry in entries:
  protection=Image.open(original_run/f'attempt-{entry["number"]:02}'/'protection.png').convert('L')
  evidence={'kind':'upper','cloth':cloth,'human':human,'opaqueSource':np.asarray(source.getchannel('A'))>0,'protected':np.asarray(protection)>0,'primary':np.asarray(Image.open(original_run/'coarse.png').convert('L'))>0}
  primary,proof=grounding.propose(evidence,entry['plan'])
  if primary is not None:choices.append((len(entry['independentReview'].get('leaks',[])),len(entry['independentReview'].get('misses',[])),entry['number'],entry,proof))
 if not choices:raise ValueError('原计划没有足够双解析器支持的实际商品类别证据')
 # Reuse the latest original paid plan whose subtype has independent source
 # support. Earlier bad-coarse review scores must not pick a new geometry.
 _,_,number,entry,proof=max(choices,key=lambda v:v[2])
 return {'version':VERSION,'fromNativeTaskId':row['id'],'originalTaskId':original['id'],'originalDigest':digest(original),'nativeFailureDigest':digest(row),
  'sourcePixelSha256':failed['sourcePixelSha256'],'sourcePlanNumber':number,'plan':copy.deepcopy(entry['plan']),'planSha256':digest(entry['plan']),
  'priorReview':copy.deepcopy(entries[-1]['independentReview']),'subtypeProof':proof,'nativeFailureManifestSha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),
  'originalGlobalPlansConsumed':3,'newGlobalPlansSubmitted':0,'localReprocessingMaximum':1,'newIndependentReviewsMaximum':1,'qualityThresholdsChanged':False,'originalFailuresPreserved':True,'newCoordinatesAdded':0}

def eligible(row,get,data_root):
 try:freeze(row,get,data_root);return True
 except (ValueError,KeyError,OSError,TypeError,IndexError):return False

class Backend(selection.LocalBackend):
 def __init__(self,scope):self.scope=scope
 def identity(self):return {**super().identity(),'groundedSubtypeReplay':{k:self.scope[k]for k in('version','fromNativeTaskId','originalTaskId','sourcePixelSha256','planSha256')}}
 def augment_evidence(self,source,evidence):
  updated,proof=grounding.rebind(source,evidence,self.scope['plan'])
  if not proof['applied']:raise ValueError('实际本地模型标签未重现原商品类别证据')
  return updated
 def prior_independent_review(self):return copy.deepcopy(self.scope['priorReview'])

def perform(row,parent,source,explicit,vision,save,data_root,get):
 scope=freeze(parent,get,data_root)
 if(any(row.get(k)!=parent.get(k)for k in('productId','productName','inputs','assetSha256','visionIdentity'))or selection._pixels(source,'RGBA')!=scope['sourcePixelSha256']):raise ValueError('类别接续的商品、实际源图或自有模型改变')
 row['groundedSubtypeReplay']=scope;save(row)
 def callback(instruction,context,pictures):
  if instruction.startswith(selection.PLAN_INSTRUCTION.replace('{kind}','upper')):
   receipt={k:scope[k]for k in('originalTaskId','sourcePlanNumber','planSha256','originalGlobalPlansConsumed','newGlobalPlansSubmitted')};receipt['replayedAsHypothesis']=True;row.setdefault('reusedPlans',[]).append(receipt);save(row);return {'result':copy.deepcopy(scope['plan']),'receipt':receipt}
  extra=[];regions=[]
  for report in(scope['priorReview'].get('misses',[])+scope['priorReview'].get('leaks',[]))[:4]:
   x,y=selection._point(report['point'],source.size);left=max(0,min(source.width-256,x-128));top=max(0,min(source.height-256,y-128));box=[left,top,min(source.width,left+256),min(source.height,top+256)];extra.extend([pictures[0].crop(box),pictures[1].crop(box)]);regions.append({'sourcePixelBox':box,'oldReportIsHypothesis':True,'sourceImageIndex':len(pictures)+len(extra)-1,'overlayImageIndex':len(pictures)+len(extra)})
  return vision(instruction+' Additional raw-source/actual-overlay crops cover the original missed hems and protection concerns; all original complete source and numeric gates remain required.',{**context,'sourceBoundDetailPairs':regions,'originalGlobalPlansConsumed':3,'newGlobalPlansSubmitted':0},pictures+extra)
 mask,receipt=selection.prepare(source,'upper',vision=callback,cache_root=Path(data_root)/'automatic-garment-selection',protected=explicit,local_backend=Backend(scope),vision_metadata=row['visionIdentity'],subject={'productName':row.get('productName'),'target':row.get('productName'),'role':'source_garment'},max_attempts=1)
 receipt['groundedSubtypeReplay']=copy.deepcopy(scope);return mask,receipt

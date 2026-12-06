"""Independent mask proof + exact source transform, tied to delivered bytes."""
import copy,hashlib,io,json,sqlite3
from contextlib import closing
import numpy as np
from PIL import Image
import app_paths
VERSION='verified-original-source-main-measurement-v1'
FLAGS=('targetCategoryCorrect','maskOnlyTargetGarment','maskExcludesBackground','maskExcludesSkinShoesBagAndOtherClothes','selectedPixelsSupportedBySource','completeVisibleGarmentRetained','neutralWhiteBackgroundAlreadyPresent')

def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def storage():
 app_paths.DATA.mkdir(parents=True,exist_ok=True)
 conn=sqlite3.connect(app_paths.DATA/'source-main-measurements.sqlite3',timeout=20)
 conn.execute('CREATE TABLE IF NOT EXISTS measurements(sha TEXT PRIMARY KEY,body TEXT NOT NULL)')
 conn.execute('CREATE TABLE IF NOT EXISTS source_consensus_measurements(sha TEXT PRIMARY KEY,body TEXT NOT NULL)')
 conn.commit();return conn
def verified(v):return isinstance(v,dict)and all(v.get(k)is True for k in FLAGS)and v.get('issues')==[]and isinstance(v.get('observations'),str)and bool(v['observations'].strip())

def valid_record_response(record):
 import source_main_cutout
 if record.get('version')==source_main_cutout.CERTIFICATE:return source_main_cutout.verified(record.get('response'))
 return record.get('version')==VERSION and verified(record.get('response'))
def register(record,engine):
 if not valid_record_response(record):raise ValueError('原片选区没有独立完整核实，不能作构图依据')
 value=copy.deepcopy(record);value['digest']=digest(value)
 verify(value,engine)
 with closing(storage())as conn:
  old=conn.execute('SELECT body FROM measurements WHERE sha=?',(value['imageSha256'],)).fetchone()
  if old and json.loads(old[0])!=value:raise ValueError('相同成图已有不同测量记录，不覆盖')
  conn.execute('INSERT OR IGNORE INTO measurements VALUES(?,?)',(value['imageSha256'],json.dumps(value,ensure_ascii=False)));conn.commit()
 return value
def verify(record,engine):
 if record.get('digest')!=digest({k:v for k,v in record.items()if k!='digest'})or not valid_record_response(record):raise ValueError('原片选区核实记录或签名无效')
 source,source_sha=engine.asset(record['sourceUrl']);mask,mask_sha=engine.asset(record['sourceMaskUrl']);mapped,mapped_sha=engine.asset(record['mappedMaskUrl']);output,sha=engine.asset(record['imageUrl'])
 if(source_sha!=record['sourceSha256']or mask_sha!=record['sourceMaskSha256']or mapped_sha!=record['mappedMaskSha256']or sha!=record['imageSha256']):raise ValueError('原片、蒙版或成图字节已变化')
 geometry=record['geometry'];box=geometry['sourceBox']
 if record.get('sourceClassDisagreement')or record.get('sourceInstanceCorrection'):
  __import__('source_main_class_disagreement').verify(record,source,mask,engine)
 framing_mask=mask
 if record.get('sourceMaterialMask'):
  from source_main_material_mask import verify
  framing_mask=verify(record,engine,source,mask)
 import source_main_cutout
 is_cutout=record['version']==source_main_cutout.CERTIFICATE
 transformed=source_main_cutout.verify_matte(record,engine,source,mask)if is_cutout else source
 from foreground_native_frame import METHOD as FOREGROUND_ASPECT_METHOD,reconstruct as reconstruct_foreground
 foreground_aspect=geometry.get('method')==FOREGROUND_ASPECT_METHOD
 from foreground_native_frame import COMPLIANCE_VERSION
 compliance_foreground=foreground_aspect and geometry.get('version')==COMPLIANCE_VERSION
 if is_cutout:
  if foreground_aspect:
   if geometry.get('independentGarmentBox')!=record['response']['garmentBox']:raise ValueError('原生取景未绑定原独立范围')
  else:
   _,replayed_geometry=source_main_cutout.framed(transformed,mask,record['response']['garmentBox'])
   if replayed_geometry!=geometry:raise ValueError('原片前景取景不能从独立范围与原mask精确重放')
 from source_main_rectangular import METHOD,reconstruct
 rectangular=geometry.get('method')==METHOD
 from source_main_native_aspect import METHOD as ASPECT_METHOD,reconstruct as reconstruct_aspect
 native_aspect=geometry.get('method')==ASPECT_METHOD
 if(mask.size!=source.size or mapped.size!=output.size or len(box)!=4 or any(type(v)is not int for v in box)
    or not box[0]<box[2]or not box[1]<box[3]
    or(not(rectangular or compliance_foreground)and not(0<=box[0]<box[2]<=source.width and 0<=box[1]<box[3]<=source.height))
    or(not(native_aspect or foreground_aspect)and(box[2]-box[0]!=box[3]-box[1]or output.width!=output.height))):raise ValueError('原片蒙版尺寸或等比取景不符')
 if(geometry.get('stretched')is not False or geometry.get('selectedGarmentPixelsLost')!=0 or geometry.get('generatedPixelsAdded')!=0 or geometry.get('manualCoordinates')is not False or geometry.get('outputSize')!=list(output.size)or geometry.get('sourceSize')!=list(source.size)):raise ValueError('保真取景几何不完整')
 if foreground_aspect:
  if not is_cutout or geometry.get('scaleX')!=geometry.get('scaleY'):raise ValueError('白底原生取景必须来自已核实原前景且等比')
  expected=reconstruct_foreground(transformed,framing_mask,geometry)
 elif native_aspect:
  if is_cutout or geometry.get('scaleX')!=geometry.get('scaleY'):raise ValueError('原生比例不允许修改原片或非等比缩放')
  expected=reconstruct_aspect(transformed,framing_mask,geometry)
 else:expected=reconstruct(transformed,framing_mask,geometry)if rectangular else transformed.convert('RGB').crop(tuple(box)).resize(output.size,Image.Resampling.LANCZOS)
 if record.get('encodingParent'):
  parent=record['encodingParent'];original,original_sha=engine.asset(parent['imageUrl'])
  if original_sha!=parent['imageSha256']or original.convert('RGB').tobytes()!=expected.tobytes():raise ValueError('JPEG父图与原片变换不符')
  import generated_gallery
  wire,_=generated_gallery.prepare_delivery(__import__('image_provider').local_image(parent['imageUrl']),profile='jpeg85-no-resize-v1')
  if hashlib.sha256(wire).hexdigest()!=sha:raise ValueError('JPEG不是既定无缩放编码，不能继承测量')
 elif expected.tobytes()!=output.convert('RGB').tobytes():raise ValueError('输出不等于原片自动取景和等比缩放')
 # Rebuild the conservative lower-bound mask from the original verified mask.
 import cv2
 eroded=Image.fromarray((cv2.erode((np.asarray(mask.convert('L'))>240).astype('uint8'),np.ones((3,3),'uint8'))*255).astype('uint8'))
 expected_mask=eroded.crop(tuple(box)).resize(output.size,Image.Resampling.NEAREST)
 if mapped.convert('L').tobytes()!=expected_mask.tobytes():raise ValueError('原选区几何映射不符')
 selected=np.asarray(mask.convert('L'))>8;ys,xs=np.nonzero(selected)
 if not len(xs)or not(box[0]<=xs.min()and box[1]<=ys.min()and box[2]>xs.max()and box[3]>ys.max()):raise ValueError('取景裁掉了原选区')
 return mapped
def measurement(sha,kind,role):
 if role!='main'or kind not in('upper','lower','full'):return None
 with closing(storage())as conn:row=conn.execute('SELECT body FROM measurements WHERE sha=?',(sha,)).fetchone()
 if not row:return None
 record=json.loads(row[0])
 if record['kind']!=kind:return None
 import image_engine as engine
 mapped=verify(record,engine)
 from source_main_coverage_recheck import supplemental_measurement
 mapped,supplement=supplemental_measurement(record,mapped,engine)
 import cv2
 union=np.asarray(mapped.convert('L'))==255
 area=float(union.mean());ys,xs=np.nonzero(union)
 box=[float(xs.min()/mapped.width),float(ys.min()/mapped.height),float((xs.max()+1)/mapped.width),float((ys.max()+1)/mapped.height)]if len(xs)else None
 result={'model':record['version'],'kind':kind,'coverage':round(area,4),'box':box,'coverageAggregation':'all_independently_owned_verified_source_pixels_v1','verifiedComponentCount':int(cv2.connectedComponents(union.astype('uint8'),connectivity=8)[0]-1),'countedPixels':int(union.sum()),'canvasPixels':int(union.size),'refinement':None,'measurementSha256':record['digest'],'sourceTaskId':record['taskId'],'sourcePixelGeometryVerified':True,'independentSourceMaskReview':record['response'],'scope':'independently verified conservative source-garment pixels under exact transform; not an inherited QA pass','pixelsModified':None if record.get('backgroundMatte')else 0,'backgroundPolicy':(record.get('backgroundMatte')or{}).get('policy'),'sourceGarmentCoreRgbPreserved':True if record.get('backgroundMatte')else None}
 if supplement:
  result.update(measurementSha256=supplement['digest'],additionalSourceMaskReview=supplement['review'])
 return result
def bind_delivery(raw,delivered,delivery,engine):
 sha=hashlib.sha256(raw).hexdigest()
 with closing(storage())as conn:row=conn.execute('SELECT body FROM measurements WHERE sha=?',(sha,)).fetchone()
 if not row:return
 record=json.loads(row[0]);verify(record,engine)
 if hashlib.sha256(delivered).hexdigest()==sha:return
 if delivery.get('transformation',{}).get('profile')!='jpeg85-no-resize-v1':raise ValueError('原片派生主图只支持经验证的不缩放JPEG85交付')
 import generated_gallery
 expected,_=generated_gallery.prepare_delivery(raw,profile='jpeg85-no-resize-v1')
 if expected!=delivered:raise ValueError('交付编码不符')
 delivered_sha=hashlib.sha256(delivered).hexdigest()
 with closing(storage())as conn:old=conn.execute('SELECT body FROM measurements WHERE sha=?',(delivered_sha,)).fetchone()
 if old:
  existing=json.loads(old[0]);verify(existing,engine)
  if existing.get('encodingParent',{}).get('imageSha256')!=sha:raise ValueError('相同JPEG已有不同来源')
  return
 # Preserve the actual JPEG encoding, never re-encode it through PNG cache().
 import uuid
 target=app_paths.DATA/'uploads'/(uuid.uuid4().hex+'.jpg');target.write_bytes(delivered)
 parent={'imageUrl':record['imageUrl'],'imageSha256':record['imageSha256']}
 record.pop('digest',None);record.update(imageUrl='/uploads/'+target.name,imageSha256=hashlib.sha256(delivered).hexdigest(),encodingParent=parent)
 register(record,engine)

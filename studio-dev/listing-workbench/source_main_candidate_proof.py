"""Source-pixel proof for internal candidate reuse; not a gallery permission."""
from image_engine_suite_revision import passed
def preserved_main_proof(task,row,engine):
 if row.get('productionMethod')==__import__('commercial_image_review').METHOD:
  return __import__('commercial_image_review').verify_photo(row,engine)
 # Recovery is internal to this not-yet-completed suite. Do not call the final
 # gallery's task-completed gate, and do not grant it a delivery permission.
 import source_main_measurement as measured,source_main_cutout
 record=row.get('sourcePixelMainProof')or{};mask=measured.verify(record,engine)
 background=task['request'].get('sourceMainBackgroundPolicy')
 foreground_source=(background==source_main_cutout.POLICY
  and row.get('sourceMainBackgroundPolicy')==background and record.get('version')==source_main_cutout.CERTIFICATE)
 original_white_source=(background is None and row.get('sourceMainBackgroundPolicy') is None
  and record.get('version')==measured.VERSION and record.get('taskId')==task['id'])
 if record.get('taskId')!=task['id']:
  from source_main_coverage_recheck import supplemental_measurement
  scope=task['request'].get('sourceMainCoverageRecheck')or{}
  if scope.get('sourceTaskId')!=record.get('taskId') or scope.get('nativeImageSha256')!=record.get('imageSha256'):
   raise ValueError('接续主图未绑定实际原生产证书')
  _,proof=supplemental_measurement(record,mask,engine)
  if (not proof or proof.get('baseDigest')!=scope.get('baseDigest')
   or proof.get('review')!=task.get('sourceCoverageIndependentReview')
   or not proof.get('digest') or proof['digest']!=row.get('sourceCoverageProofSha256')
   or proof['digest']!=row.get('compositionReview',{}).get('garment',{}).get('measurementSha256')):
   raise ValueError('接续主图缺少同一份独立计测回执')
 if (row.get('productionMethod')!='verified-source-pixel-main-v1'or row.get('providerJobId')is not None
  or row.get('sourceMainTaskId')!=task['id']
  or task['request'].get('mainProductionPolicy')!='original-source-main-v1'
  or not(foreground_source or original_white_source)
  or record.get('imageUrl')!=row.get('image')or record.get('sourceUrl')!=row.get('raw')
  or record.get('sourceSha256')!=row.get('rawSha256')or not passed(row)
  or row.get('compositionReview',{}).get('pass')is not True
  or engine.asset(row['image'])[1]!=row.get('compositionReview',{}).get('sha256')
  or not any(r==row for r in task.get('results',[]))):raise ValueError('仅保留当前原任务已独立过检、原像素与证书一致的主图，不授予图库交付权限')

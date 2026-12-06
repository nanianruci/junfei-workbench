"""Compile one source-verified image using the existing Ivyea prompt renderer."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'listing-workbench'))
import ivyea_pipeline
source=ROOT/'outputs/cyclic30-A1CL1EHU54VFT9-20261104/collected-images/B0HNP3KW79/supplier-001.jpg'
uploaded=ROOT/'listing-workbench/data/uploads/22e20be5089d4c9e9c2199d7d878be20.webp'
assert source.read_bytes()==uploaded.read_bytes()
sha=hashlib.sha256(source.read_bytes()).hexdigest()
project=json.loads((ROOT/'outputs/codex-tools-image-shot-plan-20261104.json').read_text(encoding='utf-8'))['project']
plan=project['uiPlan']
plan['product_lock']='The green and cream argyle hooded knit cardigan in image 1 is the sole product identity truth. Keep the exact visible construction. Styling jewelry is excluded.'
plan['product_profile']={'category_family':'women hooded knit cardigans','object_behavior':'soft_goods','product_colours':['deep green','cream argyle'],
 'fidelity_anchors':['deep green knitted body with exact cream argyle placement and fine diagonal lines','hood with two matching green drawstrings','six visible round brown buttons on original front placket','long sleeves with ribbed cuffs and ribbed hem','same relaxed silhouette, stitch texture and garment proportions'],
 'uncertainties':['fiber composition, back construction and exact garment measurements are unverified']}
plan['style'].update(lighting='neutral soft studio light preserving the original deep green and cream hues',product_colours=['deep green','cream'])
shot=plan['images'][0]
shot.update(visual_concept='A clean worn front-view apparel photograph on pure white, showing the complete green and cream hooded cardigan.',
 camera_direction='Keep the original front view and drape. Frame the wearer from lower face through upper thighs. Preserve the full neckline, hood, sleeves and hem inside every image edge. Hands remain in trouser pockets as in the source.',
 product_treatment='Preserve exactly six brown buttons, original argyle shapes and placement, green knit drawstrings, hood shape, ribbed cuffs and hem. Remove the styling necklace, which is not included. Keep plain white lower clothing as support. Do not add pockets, belts or embellishments. Do not invent the unseen back or turn the garment around.')
request={'productId':'IMP-US-B0HNP3KW79','slot':'Green-白底主图','model':'gpt-image-2','size':'1:1','resolution':'2K','prompt':ivyea_pipeline.compile_project(project,0),'references':['/uploads/'+uploaded.name]}
for name,value in [('codex-tools-green-reference-20261105.json',{'accountId':1,'productId':request['productId'],'sourcePath':str(source),'sourceSha256':sha,'url':request['references'][0],'reconciledFromUploadLog':True,'productionApproved':False}),('codex-tools-green-shot-plan-20261105.json',{'productId':request['productId'],'sourceSha256':sha,'planningMethod':'agent_visual_inspection_and_manual_shot_fields','compiler':'ivyea_pipeline.compile_project','project':project}),('codex-tools-green-request-20261105.json',request)]:
    (ROOT/'outputs'/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'productId':request['productId'],'promptCharacters':len(request['prompt']),'sourceSha256':sha}))

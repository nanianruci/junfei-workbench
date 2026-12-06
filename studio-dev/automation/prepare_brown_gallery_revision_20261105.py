from pathlib import Path
import json,copy,sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'listing-workbench'))
import ivyea_pipeline
plan=json.loads((ROOT/'outputs/brown-gallery-plan-20261105.json').read_text(encoding='utf-8'))
record_path=ROOT/'outputs/brown-gallery-submissions-20261105.json'
record=json.loads(record_path.read_text(encoding='utf-8'))
project=copy.deepcopy(plan['project']);project['uiPlan']['product_profile']['reference_presentation']='worn'
requests=[]
for index in (1,2,3,4):
 item=record['requests'][index]
 assert item['latest']['status']=='completed'
 reason='Whole-garment inset became an unsupported flat lay/empty collar; visible button arrangement changed.'
 item['visualReview']={'status':'needs_revision','reviewerType':'agent','reason':reason,'humanReviewed':False,'productionApproved':False}
 image=project['uiPlan']['images'][index]
 image['camera_direction']+=' Keep the source garment on the same front-facing wearer, including the inset. Do not show a flat lay or any empty collar. The total hidden button count is not established.'
 request=copy.deepcopy(plan['requests'][index]);request['slot']+='-v2';request['prompt']=ivyea_pipeline.compile_project(project,index)
 requests.append({**request,'revisionOf':item['result']['id'],'revisionReason':reason})
record_path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
with (ROOT/'outputs/brown-gallery-revision-plan-20261105.json').open('x',encoding='utf-8') as stream:
 json.dump({'accountId':1,'project':project,'requests':requests,'maximumAdditionalBudgetFen':52,'productionApproved':False},stream,ensure_ascii=False,indent=2)
print('Compiled four targeted revisions; original completed results retained.')

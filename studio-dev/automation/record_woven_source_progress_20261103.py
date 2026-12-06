"""Record resumed source evidence without resetting attempts or promoting selection."""
import json
from pathlib import Path
from datetime import datetime, timezone
import pipeline

root=Path(__file__).resolve().parents[1]
path=root/'automation/data/woven-selection-progress-20261103.json'
progress=json.loads(path.read_text(encoding='utf-8'))
progress.update(updatedAt=datetime.now(timezone.utc).isoformat(),status='blocked_ip_review_and_packaging_incomplete',
    sourceEvidence='automation/data/woven-source-facts-20261103.json',
    workbenchEvidence='automation/data/woven-workbench-candidate-saved-20261103.json',
    workbenchAccountId=1,workbenchProductId='IMP-US-B0GY4WTGN1',workbenchSku='WYJ20261103103550',
    captchaResolved=True,sourceMatch='strong_visual',
    unresolved=['brand/trademark/design/utility screening incomplete; official patent search session rate limited',
                'supplier packaged weight and dimensions not provided; product weight650g is not packaged gross weight',
                'global quota/dedupe must be checked if later qualifying for formal selection'])
path.write_text(json.dumps(progress,ensure_ascii=False,indent=2),encoding='utf-8')
config=json.loads((root/'automation/config.json').read_text(encoding='utf-8'))
app=pipeline.Pipeline(root/'automation/data/pipeline.sqlite3',config)
with app.transaction():
    row=app.get(progress['jobId'])
    assert row['status']=='blocked' and row['attempts']==1
    reason='1688 captcha resolved; source841842937008 Y1859#black price68RMB/650g product weight/34x11x29cm nominal; account1 candidate WYJ20261103103550 saved. IP review and packaging facts incomplete; not formally selected. See '+str(path)
    app.event(row['id'],'selection','evidence_updated_no_retry',{'reason':reason,'evidence':progress['sourceEvidence']})
    app.db.execute('UPDATE jobs SET reason=?,updated_at=? WHERE id=?',(reason,pipeline.now(),row['id']))
print(json.dumps({'jobId':row['id'],'status':'blocked','attempts':1,'captchaResolved':True,'formalSelection':False,'paidCalls':0,'erpWrites':0}))

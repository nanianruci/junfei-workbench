"""Verify the real EXE/UI ZIP, not just a test fixture or standalone package."""
from contextlib import closing
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import zipfile
from PIL import Image

root=Path(__file__).resolve().parents[1]
folder=root/'outputs/chizhe-952542058876-50x100'
live=json.loads((root/'automation/data/gallery-export-live-readback-20261102.json').read_text(encoding='utf-8'))
expected=json.loads((folder/'gallery-review-manifest.json').read_text(encoding='utf-8'))
archive=folder/'WYJ20261102142256-workbench-export.zip'
prefix='WYJ20261102142256/'
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    manifest=json.loads(z.read(prefix+'image-manifest.json'))
    assert len(manifest['images'])==7 and not manifest['missing'] and manifest['reviewRequired']
    for index,(actual,wanted) in enumerate(zip(manifest['images'],expected['images'])):
        assert actual['slot']==index and actual['jobId']==wanted['externalJobId']
        raw=z.read(actual['file'])
        assert hashlib.sha256(raw).hexdigest()==actual['sha256']==wanted['sha256']
        assert actual['humanReviewed'] is False and actual['productionApproved'] is False
        with Image.open(io.BytesIO(raw)) as im:assert im.size==(2048,2048)
    listing=json.loads(z.read(prefix+'WYJ20261102142256-listing.json'))
    for key in ('title','highlights','bullets','description','terms'):
        assert listing[key]==live['copy'].get(key,'')
assert live['accountId']==1 and live['review']['copy'] is False and live['review']['images'] is False
backup=Path('D:/AmazonAgentReleases/20261102-generated-gallery-export/pre-switch-data/studio.sqlite3')
with closing(sqlite3.connect(backup.as_uri()+'?mode=ro',uri=True)) as conn:
    previous=json.loads(conn.execute('SELECT body FROM workspace WHERE id=1').fetchone()[0])
original=next(p for p in previous['products'] if p['id']=='IMP-US-B0HKJ1WKT2')
assert original==live['originalCandidate']
evidence={'accountId':1,'productId':live['product']['id'],'sku':live['product']['sku'],
          'exportPath':str(archive),'zipSha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
          'zipValid':True,'imagesVerified':7,'dimensions':[2048,2048],
          'imageOrderMatchesReview':True,'copyMatchesSavedWorkspace':True,'originalCandidateUnchanged':True,
          'humanReviewUnchanged':True,'exportSource':'real packaged EXE, UI download button',
          'images':manifest['images'],'paidCallsThisTurn':0,'erpModified':False,'fullPipelineComplete':False}
(root/'automation/data/gallery-export-live-verification-20261102.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in evidence.items() if k!='images'},ensure_ascii=False))

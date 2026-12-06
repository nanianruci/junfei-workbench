import hashlib
import io
import json
from pathlib import Path
import zipfile
from PIL import Image

root=Path(__file__).resolve().parents[1]
folder=root/'outputs/chizhe-952542058876-50x100'
old=folder/'WYJ20261102142256-workbench-export.zip'
new=folder/'WYJ20261102142256-erp-compatible-workbench.zip'
with zipfile.ZipFile(old) as source, zipfile.ZipFile(new) as delivered:
    manifest='WYJ20261102142256/image-manifest.json'
    before=json.loads(source.read(manifest))['images']
    after=json.loads(delivered.read(manifest))['images']
    assert len(before)==len(after)==7
    for a,b in zip(before,after):
        assert (a['jobId'],a['imageIndex'],a['slot'],a['color'])==(b['jobId'],b['imageIndex'],b['slot'],b['color'])
        raw=delivered.read(b['file'])
        assert len(raw)<5*1024*1024
        assert hashlib.sha256(raw).hexdigest()==b['sha256']
        assert b.get('sourceSha256',b['sha256'])==a['sha256']
        assert Image.open(io.BytesIO(raw)).size==(2048,2048)
        assert not b['humanReviewed'] and not b['productionApproved']
    for path in source.namelist():
        if path.endswith(('-listing.txt','-listing.json','keywords.csv','keyword-research.json','review-research.json')):
            assert source.read(path)==delivered.read(path)
record={'productId':'1688-952542058876-CLEAR-15-50X100','accountId':1,
    'archive':str(new),'sha256':hashlib.sha256(new.read_bytes()).hexdigest(),
    'imageCount':7,'convertedCount':sum('transformation' in i for i in after),
    'checks':{'dimensions2048':True,'allBelow5MiB':True,'sourceHashesMatch':True,
        'imageOrderUnchanged':True,'listingUnchanged':True,'approvalFlagsUnchanged':True},
    'paidCalls':0,'erpWrites':0,'fullPipelineComplete':False}
(root/'automation/data/erp-image-size-live-export-20261103.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(record,ensure_ascii=False))

"""Record Codex's performed copy/visual review for this exact draft snapshot."""
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
import zipfile

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'listing-workbench'))
import agent_review

inputs=json.loads((root/'automation/data/draft-review-inputs-20261103.json').read_text(encoding='utf-8'))
p=inputs['product'];listing=inputs['listing']
before_sha=agent_review.digest(p)
folder=root/'outputs/chizhe-952542058876-50x100'
source=json.loads((folder/'source-image-review.json').read_text(encoding='utf-8'))
reference=next(i for i in source['images'] if i['path'].endswith('supplier-5.webp'))
p['masterColor']='Clear'
p['supplierColorReferences']=[{'url':reference['url'],'color':'Clear','english':'Clear',
    'sourceUrl':p['sourceUrl'],'variant':'透明【母婴级无味1.5mm】圆角 50x100cm'}]
p['assetColorBindings']={reference['url']:'Clear'}
with zipfile.ZipFile(folder/'WYJ20261102142256-workbench-export.zip') as z:
    images=json.loads(z.read(p['sku']+'/image-manifest.json'))['images']
for selected,image in zip(p['generatedGallerySelection']['items'],images):
    assert (selected['jobId'],selected['imageIndex'])==(image['jobId'],image['imageIndex'])
    selected['sha256']=image['sha256']
checks={'factsMatch':True,'noUnsupportedClaims':True,'noUnauthorizedMarks':True,'keywordRelevance':True}
record={'version':1,'accountId':1,'scope':'draft_only','reviewerType':'agent',
    'reviewer':'Codex copy and visual review','reviewedAt':datetime.now(timezone.utc).isoformat(),
    'productSha256':agent_review.product_digest(p),
    'evidence':[str(root/'automation/data/draft-review-inputs-20261103.json'),
        str(folder/'source-image-review.json'),str(folder/'detail-image-review.json'),
        str(folder/'keyword-research.json'),str(folder/'erp-compatible-20261103/contact.jpg')],
    'copy':{'sha256':agent_review.digest(listing),'checks':checks,
        'observations':'Reviewed exact saved English copy: nominal 50x100cm/1.5mm, supplier size variation and shrink allowance stated; no certification, non-toxic, heat-proof, non-slip or third-party brand promises. Keywords relevant; search volume not asserted.'},
    'images':[{'slot':i,'jobId':x['jobId'],'imageIndex':x['imageIndex'],'sourceSha256':x['sha256'],
        'checks':dict.fromkeys(agent_review.IMAGE_CHECKS,True),
        'observations':observation} for i,(x,observation) in enumerate(zip(images,[
            'White-background rolled clear rectangular PVC pad; no text, branding or accessories. Appearance consistent with supplier clear roll reference.',
            'Nominal 100x50cm schematic; 19.7x39.4in conversion, tolerance and shrink allowance stated; no exact-fit promise.',
            'Desk scene with transparent rolled pad; furniture is scene context, no included-accessory claim.',
            'Transparent pad corner over wood; continuous edge and visible tabletop, no performance certification.',
            'Rounded rectangular corner illustration; no third-party marks or safety promises.',
            'Clear rectangular pad on desk; no extra product components or printed marks.',
            'Measuring guide states nominal 100x50cm, supplier variation and shrink allowance; illustration label visible.'
        ]))],
    'limitations':['Visual comparison to supplier references, not physical sample measurement.',
        'AI-generated product scenes; not proof of exact delivered colour, thickness or surface finish.',
        'Draft preparation only; no live publication or patent clearance implied.']}
p['agentDraftReview']=record
report={'revision':inputs['revision'],'productBeforeSha256':before_sha,
    'product':p,'review':record,'listingSha256':agent_review.digest(listing)}
(root/'automation/data/draft-review-prepared-20261103.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'images':len(images),'copyChars':len(listing['title']),'termsBytes':len(listing['terms'].encode()),'scope':record['scope']}))

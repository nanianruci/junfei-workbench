"""Prepare an evidence-bound draft completion update; no database mutation."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys,copy
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT/'listing-workbench'))
import agent_review
inputs=json.loads((ROOT/'outputs/brown-four-colour-live-inputs-20261105.json').read_text(encoding='utf8'))
readback=json.loads((ROOT/'outputs/brown-four-colours-saved-gallery-readback-20261105.json').read_text(encoding='utf8'))
assert readback['status']=='four_colours_sixteen_variants_saved_and_verified'
assert len(readback['verifications'])==16 and len({v['sku'] for v in readback['verifications']})==16
p=copy.deepcopy(inputs['product']);listing=copy.deepcopy(inputs['listing']);review=p['agentDraftReview']
assert review['productSha256']==agent_review.product_digest(p)
assert review['copy']['sha256']==agent_review.digest(listing)
assert 'Dark round buttons' in listing['bullets']
listing['bullets']=listing['bullets'].replace('Dark round buttons','Round buttons')
p['erpProductionDraft'].update(status='draft_saved_all_colour_images_verified',draftId='172581550',galleryCount=28,verifiedChildCount=16,
 imageVerification='outputs/brown-four-colours-saved-gallery-readback-20261105.json',saved=True,published=False)
review['reviewedAt']=datetime.now(timezone.utc).isoformat()
review['evidence']+= [str(ROOT/'outputs/brown-four-colours-saved-gallery-readback-20261105.json'),str(ROOT/'outputs/WYJ20261104131157-four-colours-28-images-preview.jpg')]
review['copy']['sha256']=agent_review.digest(listing)
review['copy']['observations']='Rechecked existing source-bound listing; removed only the all-colours Dark button shade adjective. No added claims or product facts.'
review['limitations']=['Draft review only; not human approval or publication. All 28 images were visually compared and the 16-child ERP draft was saved and reopened.','Camel supplier SKU preview is marked AI generated and used only as a colour guide; physical colour confirmation remains required.','Fees remain reserved estimates, not a settled provider bill.']
review['productSha256']=agent_review.product_digest(p)
out={'revision':inputs['revision'],'productId':p['id'],'beforeProduct':inputs['product'],'beforeListing':inputs['listing'],'product':p,'listing':listing,'reviewScope':'draft_only'}
with (ROOT/'outputs/brown-four-colour-completion-prepared-20261105.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2)
print(json.dumps({'productId':p['id'],'galleryCount':28,'savedChildVariants':16,'publishStatus':'not_published'},ensure_ascii=False))

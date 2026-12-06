"""Prepare exact existing delivery assets; makes no network calls."""
import hashlib,json,zipfile
from pathlib import Path
from datetime import datetime,timezone

root=Path(__file__).resolve().parents[1]
data=root/'automation/data'
delivery=json.loads((data/'woven-delivery-verification-20261103.json').read_text(encoding='utf-8'))
copy=json.loads((data/'woven-listing-reviewed-draft-20261103.json').read_text(encoding='utf-8'))['copy']
archive=Path(delivery['archive'])
assert hashlib.sha256(archive.read_bytes()).hexdigest()==delivery['archiveSha256']
dest=root/'outputs/WYJ20261103103550/erp-assets'
dest.mkdir(exist_ok=True)
assets=[]
review=data/'woven-agent-production-review-20261103.json'
with zipfile.ZipFile(archive) as z:
    for item in delivery['images']:
        content=z.read(item['file'])
        assert hashlib.sha256(content).hexdigest()==item['sha256']
        target=dest/Path(item['file']).name
        if target.exists(): assert target.read_bytes()==content
        else: target.write_bytes(content)
        assets.append(dict(path=str(target),sha256=item['sha256'],width=2048,height=2048,purpose='reviewed_product_image',reviewed=True,rightsBasis='user_default_supplier_use_not_supplier_license',sourceUrl='https://detail.1688.com/offer/841842937008.html',noUnauthorizedMarks=True,evidence=str(review)))
record=dict(checkedAt=datetime.now(timezone.utc).isoformat(),reviewer='Codex agent',humanReviewed=False,accountId=1,productId=delivery['productId'],sku=delivery['sku'],scope='agent_visual_and_copy_review_for_erp',sourceReference='tmp/woven-supplier/12.img',checks=['Matte black woven body, smooth single arched handle, deep drape match supplier Y1859 black image; shiny and long-strap variants excluded','Dimensions34x11x29cm and tolerance1-3cm match supplier statement; not packaging dimensions','No visible third-party marks; image text checked for spelling and unsupported performance claims','Lifestyle props not described as included; no interior or invented accessory images','Buyer copy excludes internal warnings and unsupported performance claims'],limitations=['Visual comparison to supplier photos, not physical sample verification','650g is supplier listed product weight; no verified packaged gross weight or packaging dimensions'],images=assets,copySha256=hashlib.sha256(json.dumps(copy,ensure_ascii=False,sort_keys=True).encode()).hexdigest())
review.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
evidence=str(data/'woven-listing-reviewed-draft-20261103.json')
request=dict(accountId=1,productId=delivery['productId'],store='示例简称护照4-美国',marketplace='US',mode='library_draft',sourceUrl=assets[0]['sourceUrl'],sku=delivery['sku'],brand='Generic',manufacturer='Generic',title=copy['title'],description=copy['description'],bullets=copy['bullets'].splitlines(),terms=copy['terms'],notes='Y1859# black matte PU. User-fixed USD38.47; supplier listed product weight650g, not verified packed gross weight. Package dimensions unavailable.',evidence={k:evidence for k in ['sourceUrl','title','description','bullets','terms']},commerce=dict(currency='USD',price='38.47',variants=[dict(sku=delivery['sku']+'-BLACK',color='Black',size='',price='38.47')],evidence=dict(price=str(data/'woven-publication-authorization-20261103.json'),variants=str(data/'woven-source-facts-20261103.json'))))
payload=dict(request=request,assets=assets,bindings=[dict(sku=delivery['sku']+'-BLACK',indices=list(range(7)))])
target=data/'woven-erp-library-input-20261103.json'
target.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(input=str(target),images=len(assets),archiveVerified=True),ensure_ascii=False))

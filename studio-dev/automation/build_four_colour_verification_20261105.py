"""Write a new verification-only round for the saved 16-child draft."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent/'automation/ego-rounds/workbench-image-20261104'
source=(ROOT/'round-138-check-saved-brown-camel.mjs').read_text(encoding='utf8')
source=source.replace('brown-camel-saved-gallery-readback-20261105.json','brown-four-colours-saved-gallery-readback-20261105.json')
source=source.replace("[['Brown','brown-erp-image-binding-20261105.json'],['Camel','brown-erp-Camel-image-binding-20261105.json']]","[['Brown','brown-erp-image-binding-20261105.json'],['Camel','brown-erp-Camel-image-binding-20261105.json'],['Light Pink','brown-erp-Light-Pink-image-binding-20261105.json'],['Yellow','brown-erp-Yellow-image-binding-20261105.json']]")
source=source.replace('brown_camel_eight_variants_saved_and_verified','four_colours_sixteen_variants_saved_and_verified')
source+='''
const wb=amazonTask.page('p1'),live=JSON.parse((await wb.fetch('/api/state')).body);
const p=live.state.products.find(p=>p.id==='IMP-US-B0HQ6T361R');if(!p||p.brand!=='KIMEETOL')throw Error('Owned product unavailable');
await fs.writeFile(root+'outputs/brown-four-colour-live-inputs-20261105.json',JSON.stringify({revision:live.revision,product:p,listing:live.state.copy[p.id+'-US']},null,2),{flag:'wx'});
const b=JSON.parse((await wb.fetch('/api/image/budget?productId='+p.id)).body);
const used=b.reservations.filter(x=>x.productId===p.id).reduce((n,x)=>n+(x.state==='reserved'?x.reservedFen:x.actualFen),0);
if(b.limits.perProductFen!==800)throw Error('Scoped budget not deployed');
await fs.writeFile(root+'outputs/brown-four-colour-final-budget-20261105.json',JSON.stringify({productId:p.id,perProductFen:b.limits.perProductFen,reservedFen:used,settled:false,quoteBasis:'USD daily FX plus buffer'},null,2));console.log({productBudgetFen:b.limits.perProductFen,reservedFen:used,settled:false});
'''
with (ROOT/'round-152-verify-sixteen-saved-galleries.mjs').open('x',encoding='utf8') as f:f.write(source)
print('Prepared saved-draft verification round')

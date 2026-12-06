import fs from 'node:fs/promises';
import {validateLibraryPackage} from '../junfei-publisher/ego-library-package.mjs';
import {validLibraryVariantSku} from '../junfei-publisher/ego-library-draft.mjs';
const path=new URL('./data/library-diagnostic-candidate-20261103.json',import.meta.url);
const record=JSON.parse(await fs.readFile(path,'utf8'));
await validateLibraryPackage(record.candidate);
for(const binding of record.candidate.bindings){
 if(!validLibraryVariantSku(binding.sku))throw Error('Child SKU rejected');
}
console.log(JSON.stringify({offlinePackageValid:true,images:record.candidate.assets.length,
 sku:record.candidate.request.sku,childSkus:record.candidate.bindings.map(b=>b.sku),
 erpCalls:0,backend422Cause:'unknown'}));

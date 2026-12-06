import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import {makePlan,deletePlannedPictures,reconcilePendingDeletion} from './erp_image_cleanup.mjs';
import {pathToFileURL} from 'node:url';

test('cleanup requires verified online galleries, matching backups and no other product reference',async()=>{
 const folder=await fs.mkdtemp(path.join(os.tmpdir(),'cleanup-proof-'));
 try{
  const file=path.join(folder,'source.png'),bytes=Buffer.from('test picture');
  await fs.writeFile(file,bytes);
  const sha256=crypto.createHash('sha256').update(bytes).digest('hex');
  const url='https://junfeikuajing.oss-cn-shenzhen.aliyuncs.com/u/1/source.png';
  const amazon='https://m.media-amazon.com/images/I/test.jpg';
  const input={productId:'product',store:'test',assets:[{sha256,path:file,slot:0}],urls:{[sha256]:url},goodsItems:[{sku:'child',imageIndices:[0]}]};
  const online={data:{items:[{sku:'child',asin:'B000000001',main_image:amazon,extra:{images:Array(6).fill(amazon)}}]}};
  const evidence=[{job:'old',complete:true,boards:[{input,online},{input,online}]}];
  const inventory=[{rows:[{url}]}];
  assert.equal((await makePlan(evidence,inventory,[],1)).candidates.length,1);
  assert.equal((await makePlan(evidence,inventory,[{productId:'unfinished',shas:[sha256],urls:[]}],1)).candidates.length,0);
  online.data.items[0].extra.images=[url,...Array(5).fill(amazon)];
  assert.equal((await makePlan(evidence,inventory,[],1)).candidates.length,0);
  online.data.items[0].extra.images=Array(6).fill(amazon);
  await fs.writeFile(file,'changed');
  await assert.rejects(makePlan(evidence,inventory,[],1),/hash mismatch/);
 }finally{await fs.rm(folder,{recursive:true,force:true});}
});

test('an unknown deletion is reconciled without replaying a click',async()=>{
 const folder=await fs.mkdtemp(path.join(os.tmpdir(),'cleanup-recovery-'));
 try{
  const file=pathToFileURL(path.join(folder,'journal.json'));
  const journal={status:'delete_unknown',deleted:[],batches:[{urls:['https://example.com/picture'],status:'delete_unknown'}]};
  await fs.writeFile(file,JSON.stringify(journal));
  const forbidden={goto:()=>{throw Error('Must not navigate before reconciling')}};
  await assert.rejects(deletePlannedPictures(forbidden,{candidates:[{url:'https://example.com/picture'}]},file),/Previous deletion unknown/);
  const page={evaluate:async()=>({requested:false,error:'Native delete IDs do not match the selected batch size',ids:null,result:null})};
  const result=await reconcilePendingDeletion(page,file);
  assert.equal(result.status,'ready');
  assert.equal(result.batches[0].status,'blocked_before_transmission');
  assert.deepEqual(result.deleted,[]);
 }finally{await fs.rm(folder,{recursive:true,force:true});}
});

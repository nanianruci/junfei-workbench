from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent/'automation/ego-rounds/workbench-image-20261104'
source=(ROOT/'round-152-verify-sixteen-saved-galleries.mjs').read_text(encoding='utf8')
lines=source.splitlines();lines[1]="const path=root+'outputs/brown-four-colours-saved-gallery-readback-20261105.json',record=JSON.parse(await fs.readFile(path,'utf8'));"
source='\n'.join(lines)+'\n';source=source.replace('for(const sku of expected.variantSkus){','for(const sku of expected.variantSkus){\n  if(record.verifications.some(v=>v.sku===sku))continue;')
source=source.replace("await erp.click('[data-saved-gallery-check=\"true\"]',{label:'核对保存后的主附图'});",'''try{await erp.click('[data-saved-gallery-check="true"]',{label:'核对保存后的主附图'});}catch(error){
   const observed=await erp.evaluate(()=>({modal:[...document.querySelectorAll('[role="dialog"][aria-label="编辑变体图片"]')].some(e=>e.getBoundingClientRect().width>0),target:!!document.querySelector('[data-saved-gallery-check]')}));
   console.log({reconcilingClick:true,sku,...observed});
   if(!observed.modal){if(!observed.target)throw error;await erp.evaluate(()=>document.querySelector('[data-saved-gallery-check]').scrollIntoView({block:'center',inline:'nearest'}));await erp.click('[data-saved-gallery-check="true"]',{label:'打开已定位子款配图'});}
  }''')
source=source.replace("await erp.click(d+' .el-dialog__footer button.el-button--default',{label:'关闭保存结果核对'});","await erp.keyboard.press('Escape');await erp.waitForFunction(()=>![...document.querySelectorAll('[role=\"dialog\"][aria-label=\"编辑变体图片\"]')].some(e=>e.getBoundingClientRect().width>0));")
with (ROOT/'round-156-finish-saved-gallery-readback.mjs').open('x',encoding='utf8') as f:f.write(source)
print('Prepared verification continuation with explicit dialog-close wait')

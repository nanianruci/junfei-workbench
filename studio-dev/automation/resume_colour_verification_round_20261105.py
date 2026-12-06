from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent/'automation/ego-rounds/workbench-image-20261104'
source=(ROOT/'round-152-verify-sixteen-saved-galleries.mjs').read_text(encoding='utf8')
lines=source.splitlines();lines[1]="const path=root+'outputs/brown-four-colours-saved-gallery-readback-20261105.json',record=JSON.parse(await fs.readFile(path,'utf8'));await erp.click(d+' .el-dialog__footer button.el-button--default',{label:'关闭上次核对窗口'});await erp.waitForFunction(()=>![...document.querySelectorAll('[role=\"dialog\"][aria-label=\"编辑变体图片\"]')].some(e=>e.getBoundingClientRect().width>0));"
source='\n'.join(lines)+'\n'
source=source.replace('for(const sku of expected.variantSkus){','for(const sku of expected.variantSkus){\n  if(record.verifications.some(v=>v.sku===sku))continue;')
source=source.replace("await erp.click(d+' .el-dialog__footer button.el-button--default',{label:'关闭保存结果核对'});","await erp.click(d+' .el-dialog__footer button.el-button--default',{label:'关闭保存结果核对'});await erp.waitForFunction(()=>![...document.querySelectorAll('[role=\"dialog\"][aria-label=\"编辑变体图片\"]')].some(e=>e.getBoundingClientRect().width>0));")
with (ROOT/'round-154-resume-saved-gallery-verification.mjs').open('x',encoding='utf8') as f:f.write(source)
print('Prepared continuation, retaining completed readbacks')

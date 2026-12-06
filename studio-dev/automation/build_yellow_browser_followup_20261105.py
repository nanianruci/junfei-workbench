"""Write reconciled yellow rounds after a read-only missing-file failure."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent/'automation/ego-rounds/workbench-image-20261104'
upload=(ROOT/'round-146-upload-yellow-gallery.mjs').read_text(encoding='utf8')
upload=upload.replace("['brown-erp-gallery-upload-20261105.json','brown-erp-Camel-gallery-upload-20261105.json','brown-erp-Yellow-gallery-upload-20261105.json']","['brown-erp-gallery-upload-20261105.json','brown-erp-Camel-gallery-upload-20261105.json','brown-erp-Light-Pink-gallery-upload-20261105.json']")
with (ROOT/'round-148-upload-yellow-gallery.mjs').open('x',encoding='utf8') as f:f.write(upload)
binding=(ROOT/'round-145-clear-bind-pink.mjs').read_text(encoding='utf8')
binding=binding.replace('Light Pink','Yellow').replace('Light-Pink','Yellow').replace('C03-','C04-').replace('pink','yellow').replace('浅粉色','黄色').replace('浅粉','黄色')
lines=binding.splitlines();lines.insert(2,"await erp.evaluate(()=>{const r=[...document.querySelectorAll('.el-table__body-wrapper tr')].find(r=>r.querySelector('input[placeholder=\"sku\"]')?.value==='WYJ20261104131157-C04-L');if(!r||r.children[3].innerText.trim()!=='Yellow')throw Error('Wrong colour');r.querySelector('.main_image').setAttribute('data-yellow-bind','true');});await erp.click('[data-yellow-bind=\"true\"]',{label:'设置黄色主附图'});await erp.waitForFunction(()=>{const d=[...document.querySelectorAll('[role=\"dialog\"][aria-label=\"编辑变体图片\"]')].find(e=>e.getBoundingClientRect().width>0);return d&&d.querySelectorAll('.product_wrap .image-box').length===28;});")
with (ROOT/'round-149-clear-bind-yellow.mjs').open('x',encoding='utf8') as f:f.write('\n'.join(lines)+'\n')
print('Created corrected yellow rounds; previous failure made no upload')

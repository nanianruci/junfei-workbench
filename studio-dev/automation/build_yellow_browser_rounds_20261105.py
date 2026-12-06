"""Write new yellow-only rounds; never execute/replay the source rounds."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent/'automation/ego-rounds/workbench-image-20261104'
source=(ROOT/'round-141-upload-pink-gallery.mjs').read_text(encoding='utf8')
source=source.replace("['brown-erp-gallery-upload-20261105.json','brown-erp-Camel-gallery-upload-20261105.json']","['brown-erp-gallery-upload-20261105.json','brown-erp-Camel-gallery-upload-20261105.json','brown-erp-Light-Pink-gallery-upload-20261105.json']")
source=source.replace('Light Pink','Yellow').replace('Light-Pink','Yellow')
with (ROOT/'round-146-upload-yellow-gallery.mjs').open('x',encoding='utf8') as f:f.write(source)
binding=(ROOT/'round-143-bind-pink-gallery.mjs').read_text(encoding='utf8')
binding=binding.replace('Light Pink','Yellow').replace('Light-Pink','Yellow').replace('C03-','C04-').replace('===21','===28').replace('pink','yellow').replace('浅粉色','黄色').replace('浅粉','黄色')
with (ROOT/'round-147-bind-yellow-gallery.mjs').open('x',encoding='utf8') as f:f.write(binding)
print('Created new yellow upload and binding rounds; neither executed')

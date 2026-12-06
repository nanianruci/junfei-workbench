"""Inspect public, observed client bundles as text; never execute downloaded code."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re, urllib.request, tempfile
files=['chunk-99cb0c4a.d8591717.js','chunk-994194b6.cd8b38d5.js','chunk-1fe3a74c.9043019f.js']
def inspect(name):
    url='https://www.junfeikuajing.com/static/js/'+name
    with urllib.request.urlopen(url,timeout=20) as r:text=r.read(12*1024*1024).decode('utf-8')
    dest=Path(tempfile.gettempdir())/('erp-public-'+name);dest.write_text(text,encoding='utf-8')
    strings=re.findall(r'[\"\']([^\"\'\n]{0,60}[\u4e00-\u9fff][^\"\'\n]{0,60})[\"\']',text)
    return {'name':name,'path':str(dest),'bytes':len(text),'messages':[s for s in strings if any(k in s for k in ['必填','请填写','至少','不能为空','变体','保存失败','保存成功','价格','产品详情'])][:45]}
for result in ThreadPoolExecutor(max_workers=3).map(inspect,files):print(result)

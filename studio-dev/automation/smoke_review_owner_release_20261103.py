"""Exercise real packaged export with an oversized synthetic cached image."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
original = root/'automation/smoke_gallery_inspection_release_20261102.py'
source = original.read_text(encoding='utf-8')
source = source.replace('20261102-generated-gallery-inspection', '20261103-agent-draft-review-owner')
source = source.replace("buf=io.BytesIO();Image.new('RGB',(1600,1600),'white').save(buf,format='PNG');raw=buf.getvalue()",
    "import random\n        buf=io.BytesIO();Image.frombytes('RGB',(1600,1600),random.Random(19).randbytes(1600*1600*3)).save(buf,format='PNG');raw=buf.getvalue()\n        assert len(raw)>5*1024*1024")
source = source.replace("assert z.read(item['file'])==raw", "assert item['sourceSha256']==hashlib.sha256(raw).hexdigest()\n            delivered=z.read(item['file'])\n            assert len(delivered)<5*1024*1024\n            assert item['sha256']==hashlib.sha256(delivered).hexdigest()\n            assert Image.open(io.BytesIO(delivered)).size==(1600,1600)\n            assert item['file'].endswith('.jpg')")
exec(compile(source, str(original), 'exec'))

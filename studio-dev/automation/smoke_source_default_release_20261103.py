from pathlib import Path

root = Path(__file__).resolve().parents[1]
original = root / 'automation/smoke_gallery_inspection_release_20261102.py'
source = original.read_text(encoding='utf-8')
old = "EXE=Path('D:/AmazonAgentReleases/20261102-generated-gallery-inspection/AmazonAgent/AmazonAgent.exe')"
new = "EXE=Path('D:/AmazonAgentReleases/20261103-source-default/AmazonAgent/AmazonAgent.exe')"
assert old in source
source = source.replace(old, new)
anchor = "        call('/api/agent/start',{'id':task['id']})"
assert anchor in source
source = source.replace(anchor, "        assert task['supplierDefaultUse'] is True\n" + anchor)
source = source.replace("assert b'agentGeneratedGalleryStatus' in call('/agent-center.js',binary=True)",
    "assert b'if(task.supplierDefaultUse)' in call('/agent-center.js',binary=True)")
exec(compile(source, str(original), 'exec'))

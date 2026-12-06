"""Isolated packaged smoke; synthetic records, no browser or paid operations."""
from pathlib import Path
import json
from PyInstaller.archive.readers import CArchiveReader

root = Path(__file__).resolve().parents[1]
exe = Path('D:/AmazonAgentReleases/20261102-library-package-bridge/AmazonAgent/AmazonAgent.exe')
archive = CArchiveReader(str(exe))
pyz = archive.open_embedded_archive('PYZ.pyz')
assert 'agent_library' in pyz.toc, 'New bridge missing from packaged EXE'
source = (root/'automation/smoke_gallery_inspection_release_20261102.py').read_text(encoding='utf-8')
source = source.replace("EXE=Path('D:/AmazonAgentReleases/20261102-generated-gallery-inspection/AmazonAgent/AmazonAgent.exe')", 'EXE=Path('+repr(str(exe))+')')
anchor = "        # The new account has the same product ID, but no owner job rows/cache."
assert anchor in source
source = source.replace(anchor, '''        # Exercise the packaged sync_erp routing at the final tool with a
        # synthetic account-local task. No binding exists, so it must stop
        # before opening the browser, even with synthetic prerequisites.
        production=call('/api/agent/create',{'goal':'Synthetic no-binding route check','profileId':profile['id'],'productId':'smoke-product','taskMode':'production','autoSourcing':False})['task']
        with sqlite3.connect(folder/'agent-center.sqlite3') as conn:
            row=conn.execute('SELECT body FROM tasks WHERE id=?',(production['id'],)).fetchone()
            fixture=json.loads(row[0]);fixture['cursor']=7
            fixture['results']={k:{'ok':True} for k in ('facts','research','listing','images','export','junfeiPreflight')}
            conn.execute('UPDATE tasks SET body=? WHERE id=?',(json.dumps(fixture),fixture['id']))
        conn.close()
        call('/api/agent/start',{'id':production['id']})
        for _ in range(100):
            routed=call('/api/agent/task?id='+production['id'])
            if routed['status']!='running':break
            time.sleep(.1)
        assert routed['status']=='blocked', routed
        assert routed['results']['publish']['ok'] is False
        assert '产品库' in routed['results']['publish']['reason']
        capabilities=call('/api/agent/overview')['capabilities']
        assert any(c['id']=='erp-library-draft' and c['available'] for c in capabilities)
''' + anchor)
exec(compile(source, str(root/'automation/smoke_gallery_inspection_release_20261102.py'), 'exec'))
print(json.dumps({'packagedLibraryModule':True,'packagedNoBindingRouteRejected':True,'browserOperations':0,'paidCalls':0}))

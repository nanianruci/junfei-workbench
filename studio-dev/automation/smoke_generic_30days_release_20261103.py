from pathlib import Path
import sys, types
from PyInstaller.archive.readers import ZlibArchiveReader
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'listing-workbench'))
archive=ZlibArchiveReader(str(root/'build/generic-30days/AmazonAgent/PYZ-00.pyz'))
module=types.ModuleType('bundled_agent_selection')
module.__file__=str(root/'listing-workbench/agent_selection.py')
exec(archive.extract('agent_selection'),module.__dict__)
import test_agent_selection
test_agent_selection.selection=module
for name in ('test_thirty_day_window_and_legacy_seven_day_snapshot','test_generic_only_and_user_patent_skip_need_truthful_evidence'):
    getattr(test_agent_selection.SelectionTests(name),name)()
policy=module.current_policy()
assert policy['windowDays']==30 and policy['brandPolicy']['mode']=='generic_only'
assert policy['patentSearchPolicy']['mode']=='skip_by_user_instruction'
print('Bundled Generic / patent skip / 30 day boundary passed')
original=root/'automation/smoke_quote_pricing_release_20261103.py'
source=original.read_text(encoding='utf-8').replace('20261103-quote-pricing','20261103-generic-30days')
exec(compile(source,str(original),'exec'))

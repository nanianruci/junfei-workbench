"""Exercise the bundled global patent decision and isolated desktop export flow."""
from pathlib import Path
import sys
import types
from PyInstaller.archive.readers import ZlibArchiveReader

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'listing-workbench'))
archive = ZlibArchiveReader(str(root/'build/patent-policy/AmazonAgent/PYZ-00.pyz'))
module = types.ModuleType('bundled_agent_selection')
module.__file__ = str(root/'listing-workbench/agent_selection.py')
exec(archive.extract('agent_selection'), module.__dict__)
import test_agent_selection
test_agent_selection.selection = module
case = test_agent_selection.SelectionTests('test_design_screening_global_policy_requires_search_not_drawings')
case.test_design_screening_global_policy_requires_search_not_drawings()
print('Bundled global patent policy passed including no search/obvious match rejection')
original = root/'automation/smoke_quote_pricing_release_20261103.py'
source = original.read_text(encoding='utf-8').replace('20261103-quote-pricing', '20261103-patent-policy')
exec(compile(source, str(original), 'exec'))

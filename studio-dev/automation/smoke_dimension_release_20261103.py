"""Verify bundled dimensions code and seven-image isolated EXE flow."""
from pathlib import Path
import types
from PyInstaller.archive.readers import ZlibArchiveReader

root = Path(__file__).resolve().parents[1]
archive = ZlibArchiveReader(str(root/'build/dimension-match/AmazonAgent/PYZ-00.pyz'))
module = archive.extract('agent_sourcing')
functions = {item.co_name: item for item in module.co_consts if isinstance(item, types.CodeType)}
from collections import Counter
import re
scope = {'Counter': Counter, 're': re}
for name in ('_millimetres', '_dimensions_match'):
    scope[name] = types.FunctionType(functions[name], scope)
check = scope['_dimensions_match']
assert not check('50 x 100 cm', '60 x 100 cm')
assert not check('50 x 100 cm', '150 x 100 cm')
assert not check('50 x 50 cm', '50 x 100 cm')
assert check('9 x 25 inches', '22.86 x 63.5 cm')
print('Bundled dimensions regression passed')
original = root/'automation/smoke_quote_pricing_release_20261103.py'
source = original.read_text(encoding='utf-8').replace('20261103-quote-pricing', '20261103-dimension-match')
exec(compile(source, str(original), 'exec'))

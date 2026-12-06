"""Install the user-provided local skill archive without executing its contents."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import xml.etree.ElementTree as ET
from zipfile import ZipFile

source=Path('C:/Users/ExampleUser00/Downloads/技能.zip')
destination=Path('C:/Users/ExampleUser00/.codex/skills/cyclic-product-discovery')
expected_root='循环式关联挖掘选品_Skill'
with ZipFile(source) as archive:
    assert archive.testzip() is None, 'Archive CRC check failed'
    entries=[]
    for item in archive.infolist():
        name=PurePosixPath(item.filename)
        assert not name.is_absolute() and '..' not in name.parts and '\\' not in item.filename
        assert name.parts[0]==expected_root and not any(':' in part for part in name.parts)
        assert not stat.S_ISLNK(item.external_attr>>16), 'Symlinks are not allowed'
        if item.is_dir():continue
        assert item.file_size<20_000_000, 'Unexpectedly large skill file'
        relative=Path(*name.parts[1:])
        assert len(relative.parts)==1 and relative.name in {'SKILL.md','README.md','使用说明.md','选品追踪模板.xlsx'}
        entries.append((relative,archive.read(item)))
    assert len(entries)==4
    content=dict((str(p),data) for p,data in entries)
    skill_text=content['SKILL.md'].decode('utf-8-sig')
    assert re.search(r'^name:\s*cyclic-product-discovery\s*$',skill_text,re.M)
    assert re.search(r'^description:\s*\S',skill_text,re.M)
    # Inspect workbook structure only, without executing macros or formulas.
    import io
    with ZipFile(io.BytesIO(content['选品追踪模板.xlsx'])) as workbook:
        assert workbook.testzip() is None
        assert not any('vbaProject' in n or n.startswith('xl/externalLinks/') for n in workbook.namelist())
        tree=ET.fromstring(workbook.read('xl/workbook.xml'))
        sheets=[n.attrib['name'] for n in tree.findall('{*}sheets/{*}sheet')]
        assert len(sheets)==4
    # Refuse replacement; the destination was verified absent before this run.
    destination.mkdir(parents=True,exist_ok=False)
    installed=[]
    for relative,data in entries:
        target=destination/relative
        target.write_bytes(data)
        digest=hashlib.sha256(data).hexdigest()
        assert hashlib.sha256(target.read_bytes()).hexdigest()==digest
        installed.append({'file':str(target),'bytes':len(data),'sha256':digest})
record={'skill':'cyclic-product-discovery','source':str(source),'archive_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'destination':str(destination),'files':installed,'template_sheets':sheets,'executed_package_code':False,'project_config_modified':False,'verification':'CRC, path validation, frontmatter name, four expected files, installed SHA256 and workbook structure passed'}
receipt=Path('C:/Users/ExampleUser00/.codex/skill-install-records/cyclic-product-discovery-20261104.json')
receipt.parent.mkdir(parents=True,exist_ok=True)
receipt.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'installed':str(destination),'files':len(installed),'template_sheets':sheets,'receipt':str(receipt)},ensure_ascii=False,indent=2))

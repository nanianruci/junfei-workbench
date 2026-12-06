"""A+ canvas choices and private, product-independent layout presets."""
import json
import time
import uuid
from contextlib import closing

import official_image_templates as official


FORMATS = {
    'advanced': ('高级 A+', '1464x600', '1464x600'),
    'basic': ('普通 A+', '970x600', '1552x960'),
    'mobile': ('手机 A+', '600x450', '1152x864'),
}


def catalog():
    layouts = [row for row in official.catalog()['items'] if row['available'] and row['width'] > row['height']]
    formats = [{'id': key, 'name': label, 'size': size} for key, (label, size, _) in FORMATS.items()]
    return {'layouts': layouts, 'formats': formats}


def canvas_for(project, index):
    settings = project.get('aplusSettings') or {}
    if settings.get('format') in FORMATS:
        return FORMATS[settings['format']][1]
    images = (project.get('uiPlan') or {}).get('images') or []
    size = images[index].get('size') if index < len(images) else None
    return size if size in {row[1] for row in FORMATS.values()} else FORMATS['advanced'][1]


def provider_canvas(size):
    return next((carrier for _, target, carrier in FORMATS.values() if target == size), None)


def settings(data, count):
    if not isinstance(data, dict):
        raise ValueError('A+ 模板设置无效')
    format_id = data.get('format', 'advanced')
    if not isinstance(format_id, str) or format_id not in FORMATS:
        raise ValueError('请选择高级、普通或手机 A+')
    ids = data.get('layoutTemplateIds', [])
    if (not isinstance(ids, list) or len(ids) > count
            or any(not isinstance(identity, str) for identity in ids) or len(set(ids)) != len(ids)):
        raise ValueError('请选择不重复的横版模板，模板数不能超过图位数')
    allowed = {row['id'] for row in catalog()['layouts']}
    if any(identity not in allowed for identity in ids):
        raise ValueError('请选择已核验的 A+ 横版模板')
    return {'format': format_id, 'layoutTemplateIds': ids}


def database():
    import visual_studio
    conn = visual_studio.db()
    conn.execute('CREATE TABLE IF NOT EXISTS aplus_personal_templates '
                 '(id TEXT PRIMARY KEY, owner TEXT NOT NULL, body TEXT NOT NULL, created REAL NOT NULL)')
    conn.commit()
    return conn


def list_for(owner):
    with closing(database()) as conn:
        return [json.loads(row[0]) for row in conn.execute(
            'SELECT body FROM aplus_personal_templates WHERE owner=? ORDER BY created DESC', (str(owner),))]


def save(owner, data):
    if not isinstance(data, dict):
        raise ValueError('个人模板格式无效')
    name = data.get('name')
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
        raise ValueError('请输入 1–60 字的个人模板名称')
    count = data.get('count')
    if type(count) is not int or count not in (4, 5, 6):
        raise ValueError('A+ 模块张数应为 4–6')
    recipe = settings(data.get('settings'), count)
    if not recipe['layoutTemplateIds']:
        raise ValueError('保存个人模板前至少选择一个横版版式')
    tone = data.get('visualTone')
    language = data.get('language')
    if tone not in ('natural', 'studio', 'editorial') or language not in ('en', 'de', 'fr', 'es', 'it', 'ja', 'zh'):
        raise ValueError('图上语言或视觉基调无效')
    template = {'id': uuid.uuid4().hex, 'name': name.strip(), 'count': count,
                'visualTone': tone, 'language': language, 'settings': recipe}
    with closing(database()) as conn, conn:
        conn.execute('INSERT INTO aplus_personal_templates VALUES(?,?,?,?)',
                     (template['id'], str(owner), json.dumps(template, ensure_ascii=False), time.time()))
    return template

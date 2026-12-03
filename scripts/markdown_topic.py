"""Build-time adapter for the Markdown pilot; never imported by the installed CLI."""
import json
import re
import unicodedata
from pathlib import Path


SOURCE = Path('knowledge/game-creation/platform-jump.md')
TARGET = Path('terms/game-creation/platform-jump.json')
LABELS = {'玩家会怎么说': 'examples', '是什么意思': 'plain_language', '适用场景': 'when_to_use'}


def identity(text):
    return unicodedata.normalize('NFKC', text).casefold().strip().rstrip('。.!！?？').strip()


def parse_topic(text, source=SOURCE):
    title, entries, seen, current = '', [], {}, None

    def fail(line, message):
        raise ValueError(f'{source}:{line}: {message}')

    def finish():
        if current is not None:
            for label, key in LABELS.items():
                if not current.get(key):
                    fail(start, f'「{current["name"]}」缺少「{label}」')
            entries.append(current)

    def unique(kind, value, line):
        key = kind, identity(value)
        if not key[1]:
            fail(line, f'{kind}不能为空')
        if key in seen:
            fail(line, f'{kind}重复，请与第 {seen[key]} 行合并')
        seen[key] = line

    for line, raw in enumerate(text.splitlines(), 1):
        value = raw.strip()
        if not value:
            continue
        if not title and value.startswith('# ') and value[2:].strip():
            title = value[2:].strip()
        elif title and value.startswith('## '):
            finish()
            name = value[3:].strip()
            unique('术语', name, line)
            start = line
            current = {'id': identity(name), 'name': name, 'examples': []}
        else:
            field = re.fullmatch(r'(?:- )?([^：:]+)[：:]\s*(.+)', value)
            if current is None or not field or field[1] not in LABELS:
                fail(line, '请用 # 主题、## 术语，以及模板中的三个字段（每项一行）')
            key, body = LABELS[field[1]], field[2].strip()
            if key == 'examples':
                unique('白话示例', body, line)
                current[key].append(body)
            elif key in current:
                fail(line, f'「{field[1]}」只能填写一次')
            else:
                current[key] = body
    finish()
    if not entries:
        fail(1, '至少需要一个术语')
    return title, entries


def compile_topic(root, check=False):
    title, entries = parse_topic((root / SOURCE).read_text(encoding='utf-8-sig'))
    leaf = dict(schema_version='1.0.0', leaf_id=TARGET.stem, domain_id='game-creation',
                subdomain_id='game-feel', title=title, knowledge_type='term', scope='general',
                status='published', intent_ids=['describe-game-feel'], generated_from=SOURCE.as_posix(), entries=entries)
    content = json.dumps(leaf, ensure_ascii=False, indent=2) + '\n'
    path = root / TARGET
    if path.is_file() and path.read_text(encoding='utf-8') == content:
        return
    if check:
        raise ValueError(f'{TARGET} 与 Markdown 不一致，请运行 python3 scripts/build-skill.py --refresh')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    print(f'{SOURCE} → {TARGET}: {len(entries)} 条术语')

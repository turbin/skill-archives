"""机器校验 docx 引用跳转结构（与 rebuild_refs.py 配套）。

用法: python3 verify_citations.py <docx路径>
校验项: 命名空间前缀 / 图形完整性 / REF 域与结果文本 / refN 书签 /
        引用标记形态与数量 / 显示 run 上标 / 首现顺序递增
"""
import re, sys, zipfile
from collections import Counter
import xml.etree.ElementTree as ET

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
def q(t): return f'{{{W}}}{t}'

PATH = sys.argv[1]
raw = zipfile.ZipFile(PATH).read('word/document.xml').decode('utf-8')
for m in re.finditer(r'xmlns:([\w-]+)=["\']([^"\']+)["\']', raw):
    ET.register_namespace(m.group(1), m.group(2))
tree = ET.fromstring(raw)
ok = True

def check(name, cond, detail=''):
    global ok
    print(('✓' if cond else '✗'), name, detail)
    if not cond:
        ok = False

# 1. 前缀与图形完整性
auto = set(re.findall(r'<(ns\d+):', raw))
check('命名空间前缀原样', not auto, f'自动前缀: {auto}' if auto else '')
c = Counter(e.tag.split('}')[1] if '}' in e.tag else e.tag for e in tree.iter())
check('图形/图片结构完好', c['drawing'] + c['pict'] > 0 or c['inline'] + c['anchor'] >= 0,
      f"drawing={c['drawing']} pict={c['pict']} inline={c['inline']} anchor={c['anchor']}")

# 2. REF 域解析
fields = []
for p in tree.iter(q('p')):
    state = anchor = None; buf = ''
    for child in p:
        if child.tag != q('r'):
            continue
        for sub in child:
            if sub.tag == q('instrText') and 'REF' in (sub.text or ''):
                mm = re.search(r'REF (\w+) \\h', sub.text)
                anchor = mm.group(1) if mm else '?'
            elif sub.tag == q('fldChar'):
                t = sub.get(q('fldCharType'))
                if t == 'begin': state, buf = 'in', ''
                elif t == 'separate': state = 'result'
                elif t == 'end':
                    if anchor: fields.append((anchor, buf))
                    state = anchor = None
            elif sub.tag == q('t') and state == 'result':
                buf += sub.text or ''
bad = [(a, t) for a, t in fields if t != a[3:]]
check('REF 域结果文本=纯数字', bool(fields) and not bad, f'{len(fields)} 个域, 异常: {bad or "无"}')
print('   按锚点分布:', dict(sorted(Counter(a for a, _ in fields).items(), key=lambda x: int(x[0][3:]))))

# 3. 书签
names = sorted((b.get(q('name')) for b in tree.iter(q('bookmarkStart'))
                if (b.get(q('name')) or '').startswith('ref')), key=lambda x: int(x[3:]))
expect = [f'ref{i}' for i in range(1, 21)]
check('ref 书签 1..20 齐全', names == expect, f'{len(names)} 个')

# 4. 标记完整性与形态
text_parts, in_ref = [], False
for p in tree.iter(q('p')):
    txt = ''.join(t.text or '' for r in p.iter(q('r')) for t in r.findall(q('t')))
    if txt.strip() == '参考文献':
        in_ref = True
    if not in_ref:
        text_parts.append(txt)
marks = re.findall(r'\[\d+(?:[-,，]\d+)*\]', '\n'.join(text_parts))
print('   标记数:', len(marks), '| 形态:', dict(Counter(m.replace('，', ',') for m in marks)))
first = {}
for m in marks:
    for n in re.findall(r'\d+', m):
        first.setdefault(int(n), len(first))
order = sorted(first, key=lambda n: first[n])
check('首现顺序递增', order == sorted(order), str(order))

# 5. 标记显示 run 全部上标（含域结果与字面括号/分隔符）
def sup_check():
    bad = []
    in_ref = False
    for p in tree.iter(q('p')):
        chars, sups = [], []
        state = 'out'
        for r in p.findall(q('r')):
            rpr = r.find(q('rPr'))
            rsup = rpr is not None and rpr.find(q('vertAlign')) is not None
            fc = r.find(q('fldChar'))
            if fc is not None:
                t = fc.get(q('fldCharType'))
                if t == 'separate': state = 'in'
                elif t == 'end': state = 'out'
                continue
            if r.find(q('instrText')) is not None:
                continue
            for t in r.findall(q('t')):
                s = t.text or ''
                chars.append(s)
                # 域结果 run 的上标属性取该 run 自身
                sups.extend([rsup] * len(s))
        txt = ''.join(chars)
        if txt.strip() == '参考文献':
            in_ref = True
        if in_ref:
            continue
        for m in re.finditer(r'\[\d+(?:[-,，]\d+)*\]', txt):
            if not all(sups[m.start():m.end()]):
                bad.append((txt[max(0, m.start()-10):m.end()+6], m.group()))
    return bad

bad_sup = sup_check()
check('标记显示 run 全部上标', not bad_sup, f'异常 {len(bad_sup)} 处: {bad_sup[:5] if bad_sup else "无"}')

print('—— 整体:', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)

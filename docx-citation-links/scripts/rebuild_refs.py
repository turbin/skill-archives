r"""方案A重建：文后条目数字加书签 refN，正文引用改 REF 域（逐号可点跳转），统一上标。
   机制：{ REF refN \h } 显示书签文字（数字），字面"[",",","]"包在外层——合并引用[9,10,13]渲染稳定、F9不还原。
"""
import re, sys, zipfile, shutil
import xml.etree.ElementTree as ET

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
XML = 'http://www.w3.org/XML/1998/namespace'
def q(t): return f'{{{W}}}{t}'

PATH = sys.argv[1]
DRY = '--dry' in sys.argv
shutil.copy(PATH, PATH + '.bak2')

raw = zipfile.ZipFile(PATH).read('word/document.xml').decode('utf-8')
# 注册全文所有 xmlns 前缀声明（含局部声明，如 DrawingML 的 a:），否则序列化会把前缀改名成 ns0/ns1…
# 注意：不能用 raw.index('>') 截根标签（会命中 "<?xml ...?>" 里的 '>'）
for m in re.finditer(r'xmlns:([\w-]+)=["\']([^"\']+)["\']', raw):
    ET.register_namespace(m.group(1), m.group(2))
tree = ET.fromstring(raw)

# ---------- 工具 ----------
def mk_run(text, rpr_src=None, sup=False):
    r = ET.Element(q('r'))
    if rpr_src is not None or sup:
        rpr = ET.Element(q('rPr'))
        if rpr_src is not None:
            for ch in rpr_src:
                if ch.tag != q('vertAlign'):
                    rpr.append(ET.fromstring(ET.tostring(ch)))
        if sup:
            va = ET.SubElement(rpr, q('vertAlign')); va.set(q('val'), 'superscript')
        r.append(rpr)
    t = ET.SubElement(r, q('t'))
    t.text = text
    t.set(f'{{{XML}}}space', 'preserve')
    return r

def mk_field_ref(anchor, result, rpr_src):
    """{ REF anchor \\h } 显示 result"""
    out = []
    r1 = ET.Element(q('r')); fc = ET.SubElement(r1, q('fldChar'))
    fc.set(q('fldCharType'), 'begin'); fc.set(q('dirty'), '0')
    out.append(r1)
    r2 = ET.Element(q('r')); it = ET.SubElement(r2, q('instrText'))
    it.text = f' REF {anchor} \\h '; it.set(f'{{{XML}}}space', 'preserve')
    out.append(r2)
    r3 = ET.Element(q('r')); fc = ET.SubElement(r3, q('fldChar'))
    fc.set(q('fldCharType'), 'separate')
    out.append(r3)
    out.append(mk_run(result, rpr_src, sup=True))
    r4 = ET.Element(q('r')); fc = ET.SubElement(r4, q('fldChar'))
    fc.set(q('fldCharType'), 'end')
    out.append(r4)
    return out

# ---------- 0. 恢复误删的 P19 第二处 [15] ----------
n_fix = 0
for t in tree.iter(q('t')):
    if t.text and '等程度词区分。' in t.text and '了解' in t.text:
        t.text = t.text.replace('等程度词区分。', '等程度词区分[15]。')
        n_fix += 1
print('恢复误删[15]处数:', n_fix)

# ---------- 1. 书签 id 排重 ----------
exist_ids = [bs.get(q('id')) for bs in tree.iter(q('bookmarkStart'))]
next_id = max([int(i) for i in exist_ids if i and i.isdigit()] + [0]) + 1

# 兼容全角逗号"，"（改写工具常把半角逗号改成全角），命中后统一归一为半角
marker_pat = re.compile(r'\[\d+(?:[-,，]\d+)*\]')
stats = {'entry': 0, 'single': 0, 'digit': 0}

# ---------- 2. 逐段重建 ----------
in_ref = False
for p in tree.iter(q('p')):
    runs = p.findall(q('r'))
    ptext = ''.join(''.join(t.text or '' for t in r.findall(q('t'))) for r in runs)
    if ptext.strip() == '参考文献':
        in_ref = True
        continue

    if in_ref:
        # 文后条目：拆开 "[n]"，给数字 n 加书签 refN
        m = re.match(r'^\[(\d+)\]', ptext.strip())
        if not m or ptext.strip().startswith('参考文献'):
            continue
        n = m.group(1)
        # 找到含 "[n]" 开头文本的第一个 run，拆三段
        for r in runs:
            ts = r.findall(q('t'))
            txt = ''.join(t.text or '' for t in ts)
            if txt.lstrip().startswith(f'[{n}]'):
                rpr = r.find(q('rPr'))
                rpr_el = ET.fromstring(ET.tostring(rpr)) if rpr is not None else None
                lead = txt.lstrip()
                pre_ws = txt[:len(txt) - len(lead)]
                head, rest = f'[{n}]', lead[len(f'[{n}]'):]
                idx = list(p).index(r)
                p.remove(r)
                new_els = []
                if pre_ws:
                    new_els.append(mk_run(pre_ws, rpr_el))
                new_els.append(mk_run('[', rpr_el))
                bid = str(next_id); next_id += 1
                bs = ET.Element(q('bookmarkStart')); bs.set(q('id'), bid); bs.set(q('name'), f'ref{n}')
                be = ET.Element(q('bookmarkEnd')); be.set(q('id'), bid)
                new_els.append(bs)
                new_els.append(mk_run(n, rpr_el))
                new_els.append(be)
                new_els.append(mk_run(']' + rest, rpr_el))
                for el in new_els:
                    p.insert(idx, el); idx += 1
                stats['entry'] += 1
                break
        continue

    # 正文/表格：标记 run → [ + REF域 + 分隔 + REF域 + ]
    # 逐 run 处理（先验证标记不跨 run：run 内检出数 == 段落检出数）
    run_texts = [''.join(t.text or '' for t in r.findall(q('t'))) for r in runs]
    para_marks = marker_pat.findall(ptext)
    run_marks = [m for txt in run_texts for m in marker_pat.findall(txt)]
    if len(para_marks) != len(run_marks):
        has_field = any(r.find(q('fldChar')) is not None for r in runs)
        if has_field:
            print('· 已含 REF 域的段落，跳过（若混有纯文本标记需人工处理）:', ptext[:40])
        else:
            print('!! 标记跨 run，需人工处理:', ptext[:60])
        continue
    for r in list(runs):
        ts = r.findall(q('t'))
        txt = ''.join(t.text or '' for t in ts)
        if not marker_pat.search(txt):
            continue
        rpr = r.find(q('rPr'))
        rpr_el = ET.fromstring(ET.tostring(rpr)) if rpr is not None else None
        idx = list(p).index(r)
        p.remove(r)
        pos = 0
        for m in marker_pat.finditer(txt):
            if m.start() > pos:
                p.insert(idx, mk_run(txt[pos:m.start()], rpr_el)); idx += 1
            marker = m.group().replace('，', ',')
            inner = marker[1:-1]
            p.insert(idx, mk_run('[', rpr_el, sup=True)); idx += 1
            last = 0
            for dm in re.finditer(r'\d+', inner):
                if dm.start() > last:
                    p.insert(idx, mk_run(inner[last:dm.start()], rpr_el, sup=True)); idx += 1
                    stats['digit'] += 0
                for el in mk_field_ref(f'ref{dm.group()}', dm.group(), rpr_el):
                    p.insert(idx, el); idx += 1
                stats['digit'] += 1
                last = dm.end()
            if last < len(inner):
                p.insert(idx, mk_run(inner[last:], rpr_el, sup=True)); idx += 1
            p.insert(idx, mk_run(']', rpr_el, sup=True)); idx += 1
            if len(re.findall(r'\d+', inner)) == 1:
                stats['single'] += 1
            pos = m.end()
        if pos < len(txt):
            p.insert(idx, mk_run(txt[pos:], rpr_el)); idx += 1

print('统计:', stats)

# 前缀自检：序列化后不允许出现 ns0/ns1 式自动前缀（会破坏 mc:Choice Requires="wpg" 等前缀引用）
out_xml = ET.tostring(tree, encoding='unicode', xml_declaration=True).encode('utf-8')
auto_pref = set(re.findall(rb'<(ns\d+):', out_xml))
print('自动前缀:', auto_pref if auto_pref else '无 ✓')

if DRY:
    print('dry-run 结束，未写盘')
else:
    zin = zipfile.ZipFile(PATH)
    with zipfile.ZipFile(PATH + '.new', 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == 'word/document.xml':
                data = out_xml
            zout.writestr(item, data)
    zin.close()
    shutil.move(PATH + '.new', PATH)
    print('已写入', PATH)

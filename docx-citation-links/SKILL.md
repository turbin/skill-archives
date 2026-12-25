---
name: docx-citation-links
description: 构建、修复或验收 Word/WPS 文档中的论文引用体系：引用序号上标、点击跳转到文后参考文献对应条目（交叉引用/书签/REF 域）、合并引用写法、GB/T 7714 顺序编码制核对。当用户要求"引用号放右上角""点击能跳到文献列表""交叉引用/引用跳转/参考文献上标""引用域坏了修一下""检查引用能否对应到文后文献"时使用。不处理 Zotero/NoteExpress 等文献管理器的入库与著录生成。
agent_created: true
---

# docx-citation-links：论文引用上标 + 点击跳转

为 docx 构建或修复"正文引用序号（上标、可点击）→ 文后参考文献条目"的跳转体系，
并在交付前完成机器校验与真实 WPS 验收。

## 机制（唯一采用，不要换）

采用 **REF 域 + 书签** 方案，不用自动编号交叉引用、不用手工 HYPERLINK 域（取舍依据见 `references/pitfalls.md`）：

- 文后条目 "[n]" 拆为 "["、"n"、"]…" 三段，书签 `refN` 只包裹数字 n；
- 正文引用拆为 字面 "[" + `{ REF refN \h }`（逐号）+ 字面 ","/"]"，显示 run 全部设上标；
- 合并引用（如 [9,10,13]）逐号建域，数字各自可点、各跳各的条目；
- 合并引用写法先问用户：GB/T 7714 短横线式 `[9-10,13]`（缺省）或逗号式 `[9,10,13]`。

## 工作流

1. **盘点**：解包 docx 的 `word/document.xml`，统计引用标记（形态、数量、首现顺序）、
   文后条目序号、已有域/书签；以"参考文献"标题作为正文/条目分界。
2. **重建**：运行 `scripts/rebuild_refs.py <docx>`（自带备份 + `--dry` 干跑 + 前缀自检）。
   如发现引用被误删，与用户或审查基线核对后决定是否恢复。
3. **机器校验**：运行 `scripts/verify_citations.py <docx>`，须全 PASS：
   前缀原样 / 图形完好 / REF 域结果=纯数字 / ref1..20 书签齐全 / 标记形态正确 / 首现递增。
4. **真实 WPS 验收（不可跳过）**：让用户在 WPS 桌面版完成——
   ① Ctrl+单击引用号跳到文后条目；② Ctrl+A → F9 后显示零变化；③ 图表/上标完好。
   未做此步只能表述为"机器校验通过、待 WPS 验收"，**不得声称"已可用"**。
5. **交付说明**：附使用约定——含域文档只在 WPS 桌面版编辑保存（编辑器/网页版保存会清域）；
   误操作可重跑脚本恢复。

## 脚本

- `scripts/rebuild_refs.py`：书签 + REF 域重建（stdlib zipfile + xml.etree，无需第三方库）。
- `scripts/verify_citations.py`：结构终验，exit code 0/1。

运行一律用 WorkBuddy 自带 Python 绝对路径：
`/Users/yanbin/.workbuddy/binaries/python/versions/3.13.12/bin/python3`

## 注意

- 动手前先读 `references/pitfalls.md`（机制取舍、xml.etree 前缀坑、拆 run 红线、验收清单）。
- 拆 run 时不得整体 remove 含 `w:drawing`/`w:pict`/`w:br` 的 run；标记跨 run 时报警人工处理。
- 交付以脚本退出码 + verify 全 PASS 为准，不反复重读成品；用户要求核对时再查。

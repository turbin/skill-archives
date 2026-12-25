# skill-archives — 技能归档

WorkBuddy 技能的本地归档与版本管理。每个技能一个目录，保留原始内部结构（`SKILL.md` / `references/` / `scripts/` / `assets/` / `_skillhub_meta.json`）。

**恢复方式**：把任意技能目录整目录复制到 `~/.workbuddy/skills/`（用户级）或 `<工作区>/.workbuddy/skills/`（项目级）即可，目录名不要改。

> `*.zip` 总包不入 git（`.gitignore`），仅留技能目录源文件；需要分发时可随时按目录重新打包。

---

## 技能一览

| 技能 | 功能 | 一句话定位 | 依赖 |
|---|---|---|---|
| [deai-pipeline](deai-pipeline/) | 两段式去 AI 流水线编排 | 先压 AI 率，再保真校对 | deai-promax（或 deai-paper）+ humanizer-studio |
| [deai-promax](deai-promax/) | 针对检测器的深度去 AI 改写 | Stage 1 压率主力 | 零依赖（1 个诊断脚本） |
| [humanizer-studio](humanizer-studio/) | 文本人化与保真校对 | Stage 2 把重手找补回来 | 零依赖（1 个评分脚本） |
| [deai-paper](deai-paper/) | 学术写作去 AI 化 | 降级备胎 / 轻中度档 | **零依赖** |
| [docx-citation-links](docx-citation-links/) | Word/WPS 论文引用跳转体系 | 引用上标 + 点击跳转构建/修复/验收 | Python 3（stdlib only） |

---

## deai-pipeline — 两段式去 AI 流水线（编排）

**触发**：过朱雀 / 压 AI 率 / 降 AIGC / 两段式去 AI / 保真校对。适合学位论文、期刊稿、课程论文，也适合公众号/文案/网文。

把「去 AI 味」拆成职责清晰的两段并按序编排，**不许合并成一步、不许跳过 Stage 2**：

- **Stage 0 收口**：必须问明目标检测引擎（朱雀 / PaperPass·PaperYY 类 / 知网 AIGC / 未知）——决定 Stage 1 路由，不得默认；全篇稿先跑 1 个样例段确认分寸。
- **Stage 1 压率**（deai-promax）：允许下重手，目标是过检测器。
- **Stage 2 保真**（humanizer-studio）：回收过猛手法（框架密度超限 / 成语堆砌 / 生硬倒装 / 术语波及），守住学术语体与事实。

**硬性保护清单**（全程逐字不动）：术语与人名机构、引用标注与参考文献著录、数据公式量纲、图表编号标题、直接引语。

降级链路：deai-promax 不可用时，用 deai-paper 轻中度档充当 Stage 1；humanizer-studio 不可替代。

## deai-promax — 去除 AI 味道 PRO MAX 版（Stage 1 压率）

蒸馏自 12 个去 AI 味技能的合订本，按**目标检测器分型路由**选打法：

- **朱雀（腾讯 DetectAI）路线**：五维逆向——困惑度 / 突发性 / 语义连贯性 / 词汇分布 / 场景化同质化（`references/zhuque-mechanics.md`）。
- **PaperPass 型第三方统计工具路线**：书面熟语化——熟语替换、语序倒装、框架化改写（`references/paperpass-mechanics.md`，判定模型为弱假设+实测回填机制）。

内容：`references/` 六份资料（禁用词表、24 种 AI 写作模式、场景策略、网文规则、两大检测器机制）+ `scripts/zhuque_heuristic_check.py` 朱雀启发式打分（零依赖 Python3，作代理指标）。

约束：学术文本**禁用口语腔认知摩擦**（说白了/碎句/卡壳），只走书面意外性；不得为压 AI 率编造数据、引用或事实。

## humanizer-studio — 去AI味·文本人化工坊（Stage 2 保真）

支持简中/繁中/英/日四语的人化改写工作室，6 步工作流：Intake 简报 → 诊断 AI 腔 → 定强度（轻/中/重）→ 套人化规则 → 产出 → 合规过筛。

- 单独使用：`scripts/humanize.py` 出 AI 腔评分 + 套路清单；`references/ai-tells.md` 是套路词/机械排比词表。
- 流水线内：以**保真校对**模式运行——保留去 AI 成果（拆排比、删脚手架、名词化还原），回收过猛手法；书面路线里的口语腔按污染直接清除。

## deai-paper — 论文去 AI 化（学术写作专用）

**纯零依赖**（无脚本无工具，规则由 agent 直接执行），也是 deai-pipeline 的降级备胎。

工作流 5 步：确认约束（学科规范/重复率红线/绝对不能动的物料）→ 按 `references/paper-tells.md` 扫学术 tell → 改写+paraphrasing 降重 → 二遍审计 → 交付。

核心原则：**物料是圣物**（数据/人名/年份/公式/引用标号一字不动）；学术但不刻板；句式参差；hedging 要真不要假。强度档位：课程论文（重档，过知网优先）/ 投稿（轻档，保学术体面）。

## docx-citation-links — 论文引用上标 + 点击跳转

构建、修复、验收 Word/WPS 文档的论文引用体系（GB/T 7714 顺序编码制）。

**机制（唯一采用）**：REF 域 + 书签——文后条目 `[n]` 的数字加书签 `refN`，正文引用拆成字面 `[` + `{ REF refN \h }` 逐号 + 字面 `]`，全部上标；合并引用 `[9,10,13]` 逐号可点、F9 更新不还原。不用自动编号交叉引用（合并引用会被 F9 还原）、不用手工 HYPERLINK 域（编辑器保存会全清）。

**五步工作流**：盘点 → `scripts/rebuild_refs.py` 重建（自带备份 / `--dry` 干跑 / 前缀自检）→ `scripts/verify_citations.py` 机器终验（exit 0/1）→ **真实 WPS 验收 gate（不可跳过）** → 交付说明。

坑清单见 `references/pitfalls.md`：xml.etree 全前缀注册、拆 run 红线、编辑器保存清域、全角逗号漏检。含域文档**只在 WPS 桌面版编辑保存**。

---

## 维护约定

- 归档/更新技能后 `git add + commit` 留版本记录；`*.zip` 与 `.DS_Store` 不纳管。
- 市场技能目录里的 `_skillhub_meta.json` 原样保留（记录来源与 skillId），便于追溯与更新对比。
- 市场原版与本地增补可能有版本差异（如 deai-promax / humanizer-studio 的 1.1.0 增补），以归档目录内为准。

---
name: institutional-doc-design
description: "将 Markdown 草稿或研究/商业材料改写并排印为具有权威机构质感的出版级文档（HTML 与 A4 PDF），去除一维列表腔、空洞标题与默认浏览器预览感；支持联合国公文、顶级学术期刊、律所意见书、战略咨询简报（字重倒置+结论式标题）与投行撕页研报（2/3+1/3网格+三线表）五大体系，也可对接 Pandoc/XeLaTeX、Typst 与 Word 模板。"
---

# 权威机构文档设计与排版（Institutional Document Design）

把一维流式 Markdown 草稿转化为遵循二维版式网格、制度化溯源外壳与出版级微排印纪律的正式交付物（自包含打印级 HTML 与 A4 PDF）。

## 工作流程

### 1. 选择原型与核对真实性边界
先按读者与文体从五大原型中选定其一（详细参数见 [references/archetypes.md](references/archetypes.md)）：
- `un-official`：联合国 / 国际组织公文（标准报头、连续悬挂段落编号、克制单色）
- `academic-journal`：顶级学术出版（双栏对齐、严格 Booktabs 三线表、奇偶页眉思想与 DOI/基金脚注）
- `legal-brief`：律所备忘录与司法文书（法定衬线体、树状层级编号、双侧缩进判例引文）
- `strategy-brief`：四大与战略咨询简报（字重倒置眉标、结论式标题、零圆角 KPI 指标卡、Source/Note 闭环）
- `equity-research`：华尔街投行研报（深海蓝横幅、首屏 2/3 + 1/3 撕页布局、全粗体开篇结论、会计双底线合计行）

**严禁伪造权威**：绝不杜撰虚假机构名称、虚假公文号、虚假分析师牌照、虚假 DOI 或未核实的数据来源。用户未提供对应元数据时，保留中性诚实字段或留待用户填写，不得伪造背书。

### 2. 审计与重构 AI 列表腔正文
对已有 Markdown 草稿先运行零依赖审计脚本，定位结构缺陷：

```sh
python -X utf8 scripts/audit_markdown.py <input.md> --archetype <archetype>
```

对照 [references/editorial-rewrite.md](references/editorial-rewrite.md) 完成改写：
1. 将 70% 以上的碎片化无序圆点及 `* **名词：** 解释` 合并改写为逻辑递进的自然段。
2. 删除 Emoji、装饰性分隔线与多余感叹号；在咨询/研报场景下，将空洞名词标题改写为带量化判断的**结论式标题（Action Title）**。
3. 为所有数据表补全 `Exhibit N` 标题、底部 `Source:` / `Note:` 口径说明，以及规范数值格式（如 `2025A` / `2026E`、负数括号 `(12.4%)`、合计行）。

### 3. 补齐元数据并渲染输出
按 [references/rendering-engines.md](references/rendering-engines.md) 为文档添加 YAML Frontmatter，然后编译为独立 HTML 与 A4 PDF（自动调用本机 Headless Edge/Chrome，无需手动截图）：

```sh
python -X utf8 scripts/render_document.py <input.md> --theme <archetype> --output <out.html> --pdf <out.pdf>
```

若用户明确要求可编辑源码（`.tex` / `.typ` / `.docx`），按 [references/rendering-engines.md](references/rendering-engines.md) 切换 Pandoc + XeLaTeX、Typst 或机构 `.dotx` 模板管线。

### 4. 出版前成片复核
交付前逐项核对生成的 HTML / PDF：
- 首页制度外壳（文号、签发方、日期、摘要或撕页侧栏）是否完整无错位；
- 是否存在标题孤立在页尾、表格或核心指标卡跨页撕裂；
- 表格是否去除了竖线、开启等宽数字右对齐，且每张图表均有明确的来源与统计口径注释；
- 改写后的数值、单位与引文是否与原始输入严格一致。

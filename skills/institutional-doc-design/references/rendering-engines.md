# 元数据契约与渲染管线

## 1. HTML / PDF 主管线（`scripts/render_document.py`）

### 支持的 YAML Frontmatter 字段
```yaml
---
archetype: strategy-brief        # un-official | academic-journal | legal-brief | strategy-brief | equity-research
eyebrow: GLOBAL SUPPLY CHAIN BRIEF
title: 区域化采购重塑制造业交付周期与资本效率
subtitle: 基于 2024A–2026E 样本企业运营数据的实证评估
doc_id: BRIEF-2026-041
issuer: 运营策略研究组
date: 2026-12-13
classification: 内部审阅版
distribution: Limited Distribution
original_lang: Chinese
author: 张明 · 行业研究
# 法律备忘录专用（legal-brief）
to: 投资委员会
from: 合规与交易法律团队
re: 跨境供应链重组之原产地合规评估
matter_no: M-2026-019
# 学术出版专用（academic-journal）
doi: 10.0000/example.2026.001
keywords: 区域化采购, 交付周期, 供应链韧性
# 首屏结构化区（按需填写）
summary: 用两到三句交代核心背景、证据范围与主要结论（生成摘要框）。
thesis: （equity-research 开篇全粗体核心判断）区域化布局的短期资本开支已被物流与库存节约抵消……
metrics:
  - label: 交付周期变化
    value: (22.0%)
    note: 较基期缩短
  - label: 样本覆盖率
    value: 84.5%
    note: 2025A 营业收入口径
sidebar:
  - label: 核心观点
    value: 建议优先区域协同
  - label: 关键风险
    value: 短期折旧上行
  - label: 覆盖周期
    value: 2024A–2026E
disclaimer: 本文档基于公开财报与受控调研样本整理，仅供内部研究参考，不构成投资建议。
footer_left: 运营策略研究组 · 示例编号 BRIEF-2026-041
footer_right: 仅供审阅
---
```

### 正文 Markdown 约定
- **图表标题**：独立段落以 `Exhibit 1:` / `Exhibit 2:` / `表 1：` / `Figure 1:` 开头，会自动渲染为不可与表格分页拆开的 `.exhibit-title`。
- **来源与口径说明**：表格下方紧跟以 `Source:`、`Note:`、`来源：`、`注：` 开头的段落，会自动渲染为 `.source-note` 并收拢字体与间距。
- **数字与负数识别**：管道表格中纯数字、百分比、货币或括号负数 `(12.4%)` 会自动右对齐并应用 `tabular-nums`；以 `合计` / `总计` / `Total` 开头的行自动套用汇总分割线（在 `equity-research` 下为会计上单线双底线）。
- **脚注**：使用标准 `[^1]` 与底部 `[^1]: 引证内容` 语法，自动归集到底部悬挂缩进脚注区。
- **提示框**：使用 GitHub 风格 `> [!SUMMARY]` 或 `> [!NOTE]` 引用块。

### 导出命令
```sh
# 仅输出自包含 HTML（内联全部 CSS，支持直接双击打开和浏览器打印）
python -X utf8 scripts/render_document.py input.md --theme strategy-brief --output out.html

# 同时导出 A4 PDF（自动调用本机 Edge/Chrome Headless，禁用浏览器默认页眉页脚）
python -X utf8 scripts/render_document.py input.md --theme equity-research --output out.html --pdf out.pdf
```

---

## 2. 可选辅助管线（当用户明确要求可编辑源码时）

1. **学术双栏 LaTeX（Pandoc + XeLaTeX）**
   适用场景：用户需要 `.tex` 源码或向学术会议/期刊投稿。
   ```sh
   pandoc input.md -o out.pdf --pdf-engine=xelatex -V documentclass=ctexart -V classoption=twocolumn -V geometry="a4paper,margin=18mm" -V linestretch=1.25 --include-in-header=booktabs-preamble.tex
   ```
   （若本机已安装 MiKTeX/TeX Live，可优先配合 `booktabs` 宏包与 `Source Han Serif SC` / `EB Garamond`。）

2. **Typst 出版管线**
   适用场景：现代快速双栏排版与自动化报表（需本机安装 `typst`）。

3. **机构 Word 母版（`.dotx` / `python-docx`）**
   适用场景：客户要求交付可二次批注的 `.docx` 文档。可通过 `pandoc input.md -o out.docx --reference-doc=institutional-template.dotx` 绑定已配置好三线表样式、衬线/无衬线字体映射与页眉页脚的模板文件。

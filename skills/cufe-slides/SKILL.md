---
name: cufe-slides
description: "使用中央财经大学 CUFE LaTeX Beamer 模板创建、编辑和编译学术幻灯片，交付 PDF 与可编辑 TeX 源码。适用于中财风格的课程汇报、研究展示与答辩。"
---

# CUFE Slides

使用随 skill 安装的模板，无需再次下载。默认保留上游的 CUFE 蓝色、校徽、楷体中文、章节导航和页脚。原始模板位于 `assets/upstream/`，其中 `CUFE_beamer.pdf` 可作为外观参考；原始文件的来源与使用说明见 [references/upstream.md](references/upstream.md)。

## 新建与编辑

从用户的材料确定标题、作者、学院、日期、汇报时长和内容；已有明确要求时直接制作。正文采用用户提供的信息，数据与引用保留其来源。

用下列脚本在用户工作区创建工作副本。执行时，将命令中的脚本路径替换为当前 skill 内的绝对路径：

```sh
python -X utf8 scripts/new_deck.py <项目目录> --title "汇报标题" --author "姓名" --institute "中央财经大学信息学院" --short-institute "信息学院"
```

默认 `slides.tex` 使用原模板的 4:3 比例。用户要求宽屏时加 `--aspect 169`；需要完整上游演示源码时加 `--example`。脚本拒绝覆盖非空目录。后续编辑工作副本中的 `.tex`、`cufe.sty` 和 `pic/`，保留 skill 内的资源。

按汇报逻辑编写 `section` 和 `frame`。该主题会为每个 `section` 自动插入目录页，估算页数与汇报时长时计入这些页面。封面调用 `\Background` 显示校徽。采用模板原有样式；用户另有字体、比例或版式要求时调整工作副本。

涉及文献、代码、长表格、字体替换或完整示例编译时，阅读 [references/template-guide.md](references/template-guide.md)。

## 编译与交付

该模板是多文件 XeLaTeX 项目。使用已安装的 TeX Live 或 MiKTeX，在项目目录中编译，确保 `cufe.sty` 与 `pic/` 能被找到：

```sh
python -X utf8 scripts/build_slides.py <项目目录>/slides.tex
```

脚本执行三遍 XeLaTeX，在有 BibTeX 引用时插入 BibTeX 步骤；默认关闭 shell escape。PDF 和编译日志写入项目下的 `build/`。编译失败时根据日志修复源文件；缺少引擎、宏包或字体时说明具体依赖并保留源码。

检查日志中的缺字、未定义引用和溢出警告，并查看封面、正文及图表页面。调整过密内容，避免通过持续缩小字号容纳长段落。交付 PDF 与完整项目源码，说明编译状态及存在的具体问题。此模板的原生输出是 PDF 和 TeX。

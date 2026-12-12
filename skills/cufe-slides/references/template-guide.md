# 模板使用与编译

## 文件与样式

- `cufe.sty`：CUFE 蓝 `#32459a`、smoothbars 顶部章节导航、circles 内部主题、标题与页脚。每个 `\section` 自动插入一页目录。
- `pic/logo_faint.png`：封面校徽；`\Background` 使用 0.5 透明度、0.8 倍纸张高度。
- `CUFE_beamer.tex`：完整上游演示，包含公式、PSTricks 图、分栏、代码及参考文献。
- `CUFE_beamer.pdf` 与 `参考.png`：原始外观参考。

新建项目默认采用精简入口和 Fandol 中文字体集；正文执行 `\kaishu`。修改字体时同时核对正常文字、标题、粗体和页脚的缺字情况。保留短学院名与短标题参数可减少页脚溢出，例如 `\institute[信息学院]{中央财经大学信息学院}`、`\title[检索实验]{信息检索系统实验报告}`。

`new_deck.py --example` 复制完整上游源码，保留其原有封面信息及页面比例；随后直接编辑 `CUFE_beamer.tex`。该模式不应用简化入口的封面参数。

## 常用内容

代码或 verbatim 页面使用 `\begin{frame}[fragile]{标题}`。列表默认整页出现，按讲解需要添加 `\pause` 或覆盖层；覆盖层可能在 PDF 中生成多页。

图片路径相对于项目目录；优先使用 PDF、PNG 或 JPEG。图表过密时拆页或简化内容。长参考文献页可使用 `[allowframebreaks]`。

原模板采用 BibTeX 和 `alpha` 样式：

```tex
正文中的文献引用：\cite{key}。
\begin{frame}[allowframebreaks]{参考文献}
  \bibliographystyle{alpha}
  \bibliography{ref}
\end{frame}
```

先在 `ref.bib` 写入真实条目。原示例包含 `origin`，但正文没有引用；需要展示该示例条目时加入 `\nocite{origin}`。构建脚本仅在 `.aux` 中同时发现文献数据和引用时运行 BibTeX。

## 引擎与问题定位

辅助脚本需要 Python 3.10+；模板要求 XeLaTeX。精简入口需要 Beamer（含 translator 依赖）、CTeX/Fandol、TikZ/PGF、amsmath、amssymb、booktabs、graphicx 和 hyperref。完整上游示例另需 PSTricks、listings、stackengine、calligra 等包；PSTricks 图可能依赖本机 PostScript 工具链。

本模板引用多个本地文件，采用本地 XeLaTeX 或上传完整项目到 Overleaf，并选择 XeLaTeX。只上传 `.tex` 会缺少样式与校徽。无需 shell escape 的普通页面保持其关闭状态。

`build_slides.py` 在 MiKTeX 上禁用编译时自动安装宏包，遇到缺包会报告具体错误。日志保存在 `build/`；关注 `Missing character`、`Overfull`、未定义引用及字体错误。首次编译的目录与页码通常需后续两遍收敛。

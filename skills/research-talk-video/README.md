# 研究讲演视频制作

`research-talk-video` 是一项 Codex Skill，适合有图表、案例和真实操作的研究讲演与技术演示。它从讲稿和可核实资料出发，组织旁白、画面揭示、屏幕演示、片头片尾与最终交付。也可单独用于讲稿润色或已有成片的局部调整。

## 安装与使用

1. 克隆或下载 [LeoAndJellyfish/agent-skills](https://github.com/LeoAndJellyfish/agent-skills)，或通过 Claude Code Marketplace 安装 `research-talk-video`。
2. 手动安装时，将 `skills/research-talk-video/` 复制到用户目录下的 `.agents/skills/`（或 `.claude/skills/`），确认其中直接包含 `SKILL.md`。如果技能尚未出现在选择器中，请重新打开客户端。[Codex 技能文档](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)
3. 在对话中调用 `$research-talk-video`，附上讲稿、幻灯片、图表、素材或已有视频，说明此次要改的范围。

> 用 $research-talk-video 润色这份数据案例讲稿。重点打磨图表到演示的衔接，逐项核对数字和单位，并标明每次切到操作特写的时机。

> 用 $research-talk-video 制作研究讲解。先选最难讲清的一项证据，写成可连读的口播，用 30–60 秒带声样段验证布局、揭示和节奏，再制作全片。

> 用 $research-talk-video 重剪这支讲演视频的首尾。白底标题与品牌标志同进同出，首句开始时切到主题封面。片尾让品牌字标从标志右侧展开并回收，保留最后的居中定格。

## 内容

| 文件 | 用途 |
| --- | --- |
| [SKILL.md](SKILL.md) | 判断修改范围，安排从文稿到成片的工作 |
| [讲稿与演示衔接](references/narration.md) | 事实核对、句群推进、演示前后过渡及改写例 |
| [正文画面与代表样段](references/visual-storytelling.md) | 证据排版、代码与录屏聚焦、逐项揭示和带声样段验收 |
| [片头与片尾](references/bookends.md) | 双幕片头及片尾分阶段时序 |
| [配音、合成与验收](references/production.md) | 试音与声线统一、音画同步、局部编辑及交付检查 |
| [片尾渲染脚本](scripts/render_outro.py) | 使用自有标志与字标生成白底无声片段 |

## 片尾动画示例

![原创示例标志在白底上淡入、展开字标、回中定格](docs/outro-demo.gif)

示例使用原创图形和演示字标。脚本需要 Python 3.10+、Pillow 10+ 以及提供 `libx264` 的 FFmpeg。输入两个周围为透明区域的 PNG，分别为标志与字标。脚本按墨迹边界布局，输出 H.264 MP4，默认 1920×1080、24 fps。使用 `--help` 查看画幅、帧率和最后停留时长选项。

```sh
python -m pip install "Pillow>=10"
python scripts/render_outro.py --logo logo.png --wordmark wordmark.png --output outro.mp4
```

## 致谢

感谢 Apple Developer 发布技术讲座《Design for touch on Mac》。这场讲座为本技能的口播表达、演示衔接、画面编排和片头片尾的节奏提供了参考。[观看原讲座](https://developer.apple.com/videos/play/tech-talks/111456/)

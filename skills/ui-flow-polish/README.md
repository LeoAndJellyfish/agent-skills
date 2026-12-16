# ui-flow-polish · 界面与动效精修

面向 Web 和 App 的设计技能，适合精修现有页面、从零设计交互界面，或根据截图评审一条操作路径。

点开一条训练记录时，列表里的海岸缩略图会移到详情页顶部。等它移开日期所在的位置，摘要和分段配速再依次出现。返回周报时，键盘焦点和滚动位置回到原记录。右侧的 C 组展示了这个过程。

[技能指令](SKILL.md) · [三组实测与截图](examples/README.md) · [设计技能选用指南](examples/skills.md) · [致谢](#致谢)

![同一份中文跑步周报。左侧为 modern-web-guidance，中间为 de-ai-ui，右侧为 ui-flow-polish](examples/images/01-week.png)

## 安装

已使用本仓库的读者可直接复制 `skills/ui-flow-polish` 整个目录。Codex 用户级目录为 `~/.agents/skills/ui-flow-polish`，Claude Code 项目级目录为 `.claude/skills/ui-flow-polish`。安装后确认该目录下直接包含 `SKILL.md`。

也可以从仓库的插件市场安装。

```text
/plugin marketplace add LeoAndJellyfish/agent-skills
/plugin install ui-flow-polish@leoandjellyfish-agent-skills
```

## 使用

**改版**

```text
请用 $ui-flow-polish 精修订阅列表和详情，保留现有配色和路由。
中文长标题需要完整可读，返回后继续浏览先前的位置。
```

**从零设计**

```text
请用 $ui-flow-polish 设计一页适合手机的阅读周报。
读者能看出阅读时长的变化，点开某本书后能回到原来的列表项。
```

**仅评审**

```text
请用 $ui-flow-polish 评审这两张截图。指出阅读顺序、信息分组和转场衔接的问题，
标明对应位置和复查方法，保留源文件。
```

## 设计与验证

| 设计问题 | 技能如何处理 |
| --- | --- |
| 每个区域看起来同样重要 | 按任务排列主值、参照和动作，合并重复边界，保留焦点和状态提示。[视觉校样](references/visual.md) |
| 中文长名、数字和图形互相挤占 | 先试最长内容，按语义折行。对齐数字列，核对单位、基线和零值。 |
| 页面切换后找不到刚才的对象 | 选择同一对象的标题、图形或缩略图建立连接。检查中间帧，等图形移开再显示附近的文字。[转场与中断](references/motion.md) |
| 动画中断后状态出错 | 使用独立的状态更新路径，取消过期动画，复查返回、焦点和减弱动态效果。[浏览器检查](references/check.md) |

技能正文和参考文档可直接使用。离线示例使用浏览器打开。自动复测脚本另需 Node.js、Playwright 和 Chromium。

## 亲手对比

下载仓库后打开 [三组并排示例](examples/index.html)，可隐藏技能名称，分别点开 12 月 12 日的记录。想观察单项动效时，打开 [收听周报](examples/motion.html)，分别开关共享元素转场、错峰动画和数字滚动。收听时长在切换周次时变化，进入同一周详情时保持稳定。

![收听周报示例，三种动效可以独立开关](examples/images/motion.png)

## 致谢

感谢 **[吴哲轩chris](https://space.bilibili.com/356809939)** 分享两段设计演示及配套技能。

- [《怎么让ai做的app更精致？》](https://www.bilibili.com/video/BV1PZCxzrEW4/) 从点击卡片与详情页之间的联系出发，演示共享元素转场、错峰动画和数字滚动。视频中两张卡片相隔约 60 毫秒入场，实际项目可按内容与交互频率调整。
- [《为什么ai生成的ui页面一股塑料味?》](https://www.bilibili.com/video/BV16SCbzCEts/) 以数据看板演示间距统一、视觉降噪、图标与图表细化、字体与文案优化。[作者评论](https://www.bilibili.com/video/BV16SCbzCEts/#reply322706366193) 指向 [tinydesign-wq/chris-skills](https://github.com/tinydesign-wq/chris-skills)，其中的技能名为 [`de-ai-ui`](https://github.com/tinydesign-wq/chris-skills/blob/16a248fb9cab6c9ebb033fe638c5f867304c4d50/SKILL.md)。

本项目独立编写技能指令、示例与复测脚本，扩展了中文混排、转场中断、返回焦点、减弱动态及浏览器复测流程。对照示例采用模拟数据与原创图形。作者的技能与配图保留在原仓库。

参考 [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance) 的网页实现建议，以及 Product Design 的截图评审方法。本项目采用仓库的 [MIT 许可](https://github.com/LeoAndJellyfish/agent-skills/blob/main/LICENSE)。

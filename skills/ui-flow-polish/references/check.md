# 浏览器检查

可选脚本 [check-flow.mjs](../scripts/check-flow.mjs) 用于一次可安全重复的本地“进入 → 查看 → 返回”流程。适用于同一标签页的独立页面、详情或弹层。使用模拟数据和无副作用的导航控件。会重复操作页面并在本地输出截图，留意敏感信息。

需 Node.js 20 或更新版本、Playwright 和 Chromium。优先使用项目已有环境。若需要单独的测试目录，可在其中运行以下命令。

```sh
npm install --no-save playwright
npx playwright install chromium
```

在有 Playwright 的目录中，指定脚本路径、本地文件或本机地址、唯一可见的入口和返回控件 CSS 选择器，以及一个新输出目录。

```sh
node /path/to/ui-flow-polish/scripts/check-flow.mjs ./index.html '[data-item="42"]' '[data-back]' ./flow-results
```

默认检查 320、390 和 1280 像素宽度，另在 390 像素下分开测试减弱动态与隐藏 View Transitions API。每种配置各开两个独立会话，分别执行指针与键盘操作。键盘路径调用 `focus()` 定位入口和返回控件，再按 Enter。Tab 顺序应另行实测。设置 `CHROMIUM_PATH` 可指定浏览器可执行文件。

每次检查记录起点、详情和返回截图、页面水平溢出、焦点是否回到来源、页面纵向位置差与运行错误。发现超时、页面脚本异常或页面水平溢出时退出码为 1。焦点和滚动差异留给评审者判断。脚本在字体就绪后等待短暂的动画静止窗口，上限约 1.6 秒，异步长任务另行核对。报告中的 `cssStarts` 与 `namedSnapshots` 为进入详情期间观测的 CSS 事件数，JS 驱动的动画可能未计入。

截图用于核对内容、层级和终态。焦点回到邻近的合理目标、内层滚动容器、部分动画降级等需按任务另行判断。业务数值、实际动效路径、辅助技术朗读、设备手势以及连点反向操作应单独复核。

---
name: obsidian-3d-editorial
description: "黑曜石 3D 工业建模与暗黑编辑排印视觉体系（Obsidian 3D Editorial），提炼自 Resend / Resend Forge 的 Blender 暗黑硬件建模、折射玻璃与高反差衬线排版语言。当用户需要制作高级暗黑 3D 产品发布封面、YouTube 缩略图、技术博客头图、里程碑数字海报、Blender Cycles 硬件场景或暗黑产品着陆页时使用；支持七大视觉原型、Blender 参数化场景脚本、AI 生图干净底图提示词及高反差封面合成。"
---

# 黑曜石 3D 工业建模与暗黑编辑排印（Obsidian 3D Editorial）

在纯黑 `#000000` 负空间中，以**哑光喷砂炭黑 × 镜面钢琴黑 × 光学折射玻璃**的三段式材质反差，搭配**轻字重高反差衬线体（`font-weight: 400`）**与极度克制的单色功能遥测条，生成兼具物理精密感与杂志级克制的 3D 视觉与封面交付物。

## 工作流程

### 1. 选定七大视觉原型与留白构图
先依据主题与版面用途，从 [references/archetypes.md](references/archetypes.md) 选定唯一视觉原型，并严格遵循 [references/visual-grammar.md](references/visual-grammar.md) 的色彩、字体与反廉价（Anti-Slop）铁律：
- `hardware-monolith`：CNC 倒角黑曜石硬件主体 + 嵌入式发光点阵字 + 可选对称翡翠遥测柱（产品发布 / 基础设施升级）
- `refractive-glass-coin`：哑光炭黑圆盘阵列 + 厚光学折射玻璃币包裹发光徽标（迁移 / 架构升级 / 性能对比）
- `ribbed-conduit`：弯曲褶皱工业风管 + 体积光束扫出银色半月高光（管线 / 通道 / 视频教程封面）
- `chamfered-badge`：24° 倾斜大倒角哑光外框 + 凹陷钢琴黑亮面面板与生态徽标（安全 / 合作集成 / 插件公告）
- `obsidian-sphere-field`：强顶光雕塑感哑光黑球阵列衬托巨幅金属银渐变衬线数字（用户里程碑 / 关键量化指标）
- `floating-ui-glass`：虚化暗黑胶囊/微粒景深背景 + 顶部 1px 镜面高光暗黑玻璃弹窗或代码卡（功能更新 / API 指南）
- `halftone-telemetry`：纯黑底 + 精细微圆点矩阵/箭头网格 + 等宽数字遥测表或点阵地球（实时状态 / 基准测试 / 活动专题）

### 2. 生产 3D 视觉资产（两条路径二选一）
- **路径 A — Blender Cycles 物理渲染**（本机已安装 Blender 3.6 / 4.x+）：
  参考 [references/blender-studio-guide.md](references/blender-studio-guide.md)，直接运行内置程序化场景脚本生成支持 `AgX` 与窄光束棚拍布光的 `.blend` 或渲染图（支持前 5 个 3D 原型）：
  ```sh
  blender --background --python scripts/blender_obsidian_scene.py -- \
    --archetype hardware-monolith --output render.png --blend scene.blend --samples 128 --accent emerald
  ```
  未安装 Blender 时，可用标准 Python 检视各原型的几何与着色器参数：
  ```sh
  python -B scripts/blender_obsidian_scene.py --describe hardware-monolith
  ```
- **路径 B — AI 生图两阶段干净底图**（无 Blender 或快速出图）：
  按照 [references/ai-prompting-playbook.md](references/ai-prompting-playbook.md) 的两阶段法，先用提示词编译器生成**无文字、留出 45% `#000000` 安全区**的干净 3D 底图提示词（Gemini / Nano Banana / Midjourney / Flux 通用）：
  ```sh
  python -B scripts/compose_cover.py prompt --archetype refractive-glass-coin \
    --motif "GO" --title "Migrating our Email API to Go" --badge "Engineering"
  ```

### 3. 合成高反差编辑排印封面
无论是导入路径 A/B 产出的 3D 底图（`--image`），还是直接调用脚本内置的程序化 SVG/CSS 黑曜石工作室底图，均可一键合成自包含 HTML 与 Retina 2x PNG（或直接复用 [assets/tokens.css](assets/tokens.css)）：
```sh
python -B scripts/compose_cover.py compose --archetype hardware-monolith \
  --badge "Release" --title "Obsidian Engine" --motif "FORGE" \
  --accent emerald --size 1280x720 --output cover.html --png cover.png
```
若已渲染外部 3D 底图，追加 `--image render.png` 即可自动融入纯黑渐晕与 45% 文字安全区。

### 4. 成片反廉价（Anti-Slop）核查
交付前逐项校验成片与提示词：
- **背景是否为纯黑 `#000000`**：绝不使用发灰 `#1E1E24` 或蓝紫渐变底色；
- **是否零霓虹紫蓝光晕**：严禁赛博朋克品红/青紫边光，高光仅允许冷白/银灰；
- **材质是否有三段式反差**：哑光喷砂、拉丝阳极氧化与高光镜面/折射玻璃必须同框互补；
- **衬线标题是否保持轻字重 `400`**：禁止使用粗体几何黑体、3D 挤出文字或廉价斜体阴影；
- **色彩是否遵循 95% 无彩色铁律**：全画面 95% 以上为黑/炭灰/银白，至多启用 1 种功能性信号色（默认仅在遥测数据或状态点上使用翡翠绿 `#22C55E`）。

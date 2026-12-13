# AI 生图工作室提示词手册（AI Prompting Playbook）

当本机未安装 Blender、或需要快速验证概念视觉时，使用本手册与 [../scripts/compose_cover.py](../scripts/compose_cover.py) 生成高水准黑曜石 3D 画面。

---

## 1. 核心策略：两阶段干净底图法（Two-Stage Clean-Plate Workflow）

AI 生图模型（即便是最新版本）在同时控制“复杂物理材质 + 精确小字号衬线排版”时，仍容易出现字体笔画畸变、字距失衡或文字位置挤占物体的问题。因此**默认永远采用两阶段法**：

1. **阶段一（Clean Plate）**：用提示词强制生成**完全无大标题文字、一侧或局部留出 40%–45% 纯黑 `#000000` 负空间**的纯粹 Blender Cycles 棚拍 3D 渲染底图。
2. **阶段二（Editorial Composite）**：将底图传入 `scripts/compose_cover.py compose --image <render.png>`（或导入 Figma / HTML），叠加真正的 `Domaine Display` / `Source Han Serif SC` 轻字重衬线标题、磨砂胶囊标签与 `Commit Mono` 遥测条。

> 仅当用户明确要求单张直出（如社交媒体快速试稿）或仅需物体内置微文字（如机器面板上的 `FORGE` 点阵灯、水晶币内的 `GO` 徽标）时，才在提示词中加入 `--with-embedded-title`。

---

## 2. 六段式提示词结构（6-Slot Modular Prompt Architecture）

一条合格的 Obsidian 3D Editorial 提示词必须同时锁定以下 6 个槽位：

1. **Studio & Engine Anchor**：`Blender Cycles physically based studio product render, AgX high contrast color management`
2. **Hero Geometry & Composition**：明确主体几何形态、CNC 倒角细节、画面占比与**负空间安全区位置**（如 `occupying the right 55% of the frame, leaving the left 45% as pure pitch-black negative space`）
3. **Three-Tier Material Contrast**：必须点名哑光喷砂、拉丝金属与镜面/折射玻璃的反差（如 `bead-blasted matte charcoal metal paired with thick optical refractive glass and brushed dark titanium`）
4. **Lighting & Backdrop**：`pure #000000 pitch-black void background, narrow-spread overhead cool-white softbox key light, razor-thin silver rim light along chamfered bevels`
5. **Optics & Atmosphere**：`100mm telephoto lens, subtle shallow depth of field, clean micro-grain, ultra-sharp beveled edges`
6. **Strict Negative Constraints**：`no purple or neon cyberpunk glow, no colorful gradients, no grey muddy background, no plastic toy look, no floating UI text, no watermarks`

---

## 3. 编译器调用与分平台技巧

直接使用内置编译器即可按原型一键生成全套提示词与执行命令：

```sh
python -B scripts/compose_cover.py prompt \
  --archetype ribbed-conduit \
  --title "How to Activate Forge" \
  --badge "Guide" \
  --aspect 16:9
```

不同生图后端的微调要点：
- **Gemini / Nano Banana (`gemini-api image` / Antigravity `image-generator`)**：最擅长精确遵循构图留白与材质物理描述，直接保留完整英文句子与负向句段即可；若物体表面需要内置单一短词（如 `FORGE` 或 `GO`），务必用双引号标明材质（`illuminated white dot-matrix LED letters reading "FORGE"`）。
- **Midjourney (v6.1+)**：将核心描述保持在 70–90 词内，末尾追加 `--ar 16:9 --style raw --stylize 150 --no purple, neon, cyberpunk, grey background, text, typography, watermark`。
- **Flux.1 [dev / pro]**：对“灯光角度”与“相机焦距”响应极佳，保留 `100mm macro telephoto`、`narrow spread overhead softbox` 与明确十六进制 `#000000`。

---

## 4. 常见翻车排错表（Troubleshooting）

| 翻车现象 | 根因 | 修复指令 |
| --- | --- | --- |
| 画面整体泛紫/泛蓝，像廉价赛博风 | 提示词写了 `futuristic dark` 或未禁止彩色光 | 删掉 `futuristic / sci-fi / glowing neon`，强制加 `strictly achromatic monochrome, cool-white studio light only, zero purple or cyan tint` |
| 背景发灰、看得出摄影棚地板接缝 | 使用了 `studio backdrop` 或环境光太亮 | 替换为 `isolated in infinite #000000 pitch-black void, zero visible floor horizon, falloff directly into true black` |
| 物体像廉价亮面塑料玩具 | 缺乏倒角、粗糙度区分与微观颗粒 | 增加 `CNC machined chamfered bevels, fine bead-blasted micro-texture, subtle surface imperfections, heavy anodized aluminum weight` |
| 衬线标题被 AI 拼错或压在物体高光上 | 一步直出文字 | 切回默认两阶段法，生成 Clean Plate 后用 `compose_cover.py compose --image ...` 合成真字体 |

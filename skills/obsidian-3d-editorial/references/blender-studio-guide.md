# Blender Cycles 棚拍建模与渲染指南（Blender 4.x+）

本指南对应可执行脚本 [../scripts/blender_obsidian_scene.py](../scripts/blender_obsidian_scene.py)，用于在 Blender 3.6 / 4.x+ 中零外部贴图纯程序化复现 Obsidian 3D Editorial 质感。

---

## 1. 渲染引擎与色彩管理基准

| 参数项 | 推荐设定 | 说明 |
| --- | --- | --- |
| Render Engine | `CYCLES` | 必须使用路径追踪才能获得真实的折射玻璃焦散与暗部微光衰减 |
| View Transform | `AgX` | Blender 4.x 首选，高光滚降丝滑不死白；旧版退回 `Filmic` |
| Look | `AgX - High Contrast` 或 `AgX - Medium High Contrast` | 直接压缩暗部至纯净 `#000000`，同时保住极细银色描边 |
| World Background | Color `#000000`, `Strength = 0.0` ~ `0.02` | **绝不使用亮色 HDRI 环境球**；暗部必须靠纯粹虚空与局部面积光塑造 |
| Max Bounces | `Glossy = 8`, `Transmission = 12`, `Diffuse = 4` | 确保 `refractive-glass-coin` 多层透明玻璃透射不发黑 |
| Denoiser | `OPENIMAGEDENOISE` (`Albedo and Normal`) | 防止暗黑渐变出现色带或噪点斑驳 |

---

## 2. 六大核心 PBR 材质配方（Principled BSDF）

| 材质名称 | Base Color (Linear) | Metallic | Roughness | Coat / Transmission / Noise | 适用原型 |
| --- | --- | --- | --- | --- | --- |
| 喷砂哑光黑曜石（Bead-Blasted Obsidian） | `(0.015, 0.015, 0.017)` | `0.10` | `0.58` | 极细高频 `Noise Texture` (`Scale=180`) → `Bump` (`Distance=0.002`) | `hardware-monolith` 外框、`refractive-glass-coin` 背景圆盘、`chamfered-badge` 外框 |
| 拉丝阳极氧化暗钛（Brushed Anodized Charcoal） | `(0.045, 0.047, 0.052)` | `0.85` | `0.30` | 单向拉伸 `Noise` 做各向异性微拉丝法线（`Anisotropic=0.45`） | `hardware-monolith` 铭牌与散热百叶 |
| 钢琴黑镜面树脂（Piano-Black Specular） | `(0.004, 0.004, 0.005)` | `0.00` | `0.04` | `Coat Weight = 1.0`, `Coat Roughness = 0.02`, `IOR = 1.54` | `chamfered-badge` 凹陷内芯、`floating-ui-glass` 胶囊 |
| 厚光学折射玻璃（Thick Optical Glass） | `(0.96, 0.97, 0.99)` | `0.00` | `0.035` | `Transmission Weight = 0.96`, `IOR = 1.52`, 边角大倒角抓焦散 | `refractive-glass-coin` 前景主水晶币 |
| 丝绒黑曜石球体（Satin Obsidian Sphere） | `(0.012, 0.012, 0.014)` | `0.15` | `0.34` | `Specular IOR Level = 0.65`, 无强凹凸，靠平滑球面梯度捕光 | `obsidian-sphere-field` |
| 漫射点阵白光 LED（Diffused Dot-Matrix LED） | `(0.95, 0.97, 1.0)` | — | — | `Emission Strength = 12.0 ~ 18.0`，配合合成器微弱 `FOG_GLOW` | `hardware-monolith` `FORGE` 字符与玻璃币内芯 |

> **Blender 4.x Socket 兼容性提示**：Blender 4.0 将 `Clearcoat` 更名为 `Coat Weight`，`Transmission` 更名为 `Transmission Weight`，`Specular` 更名为 `Specular IOR Level`。脚本内建了双名回退映射函数 `_set_input()`。

---

## 3. 棚拍布光与长焦镜头纪律

1. **窄光束柔光箱（Narrow-Spread Area Lights）**：
   - 主光（Key Light）：`AREA` 矩形面光，置正上方偏前或左上方 `35°`，**`spread = math.radians(50)`**（关键！收窄扩散角才不会照灰背景），能量 `180W–450W`。
   - 轮廓条光（Rim Strip Light）：狭长矩形面光（如 `Size X = 0.25, Size Y = 4.5`），置物体侧后方，**`spread = math.radians(28)`**，专门在倒角与波纹边缘拉出银白色发丝高光。
2. **体积光束（仅 `ribbed-conduit` 推荐）**：
   - 在世界或独立包围盒添加极稀薄 `Principled Volume`（`Density = 0.012`, `Anisotropy = 0.72`），由左上角单盏 `SPOT` 灯斜射穿过波纹管。
3. **长焦微距视角（Telephoto Optics）**：
   - 镜头焦距锁在 **`85mm ~ 135mm`**，彻底消除广角透视畸变，赋予硬件产品建筑模型般的庄重比例；
   - 适度景深：`f/3.5 ~ f/5.6`（`obsidian-sphere-field` 可压至 `f/2.8` 让前排与远排球自然柔焦）。
4. **必须加 `Bevel` 倒角修改器**：
   - 现实中的任何 CNC 铝件或光学玻璃都不存在 0° 锐边；每个硬表面至少加 `Bevel`（`width = 0.01 ~ 0.04, segments = 4`）+ `Weighted Normal`，高光才会沿着转角流淌。
5. **合成器（Compositor）微调**：
   - 启用节点合成，仅串联一个轻量 `Glare (FOG_GLOW, threshold=2.0, mix=-0.7, size=7)` 让白色 LED 与玻璃边缘发出物理微晕，绝不使用夸张射线辉光。

---

## 4. 一键运行示例

```sh
# 渲染精密硬件单体（含翡翠绿基调布光对比）
blender --background --python scripts/blender_obsidian_scene.py -- \
  --archetype hardware-monolith --output render_monolith.png --blend monolith.blend --samples 128

# 渲染折射水晶币（左侧自动留出 45% 纯黑标题安全区）
blender --background --python scripts/blender_obsidian_scene.py -- \
  --archetype refractive-glass-coin --output render_coin.png --samples 160
```

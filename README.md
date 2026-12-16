# Agent Skills

`LeoAndJellyfish/agent-skills` 是我的开源 AI Agent Skills 汇总仓库与统一索引，遵循 [Agent Skills 开放规范](https://agentskills.io/specification)，兼容 **Codex**、**Claude Code**、**Gemini CLI**、**OpenCode**、**Cursor** 等主流客户端。

- **轻量与中小型 Skill** 直接收拢在本仓库 [`skills/`](skills/) 目录下集中维护；
- **带有独立发版周期或完整评测/测试套件的旗舰 Skill** 保留独立仓库，并通过本仓库的 [`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) 统一索引。

---

## 仓内 Skills（10 个）

| 技能 | 分类 | 适用场景 | 附带资源 |
| --- | --- | --- | --- |
| [`collaborative-development`](skills/collaborative-development/SKILL.md) | 开发与工程交付 | 多阶段软件开发、重构或工程交付：先定路线与取舍，再并行推进并核查交接 | `agents/openai.yaml` |
| [`github-issue-to-release`](skills/github-issue-to-release/SKILL.md) | 开发与工程交付 | 证据驱动的 GitHub 交付闭环：Issue → 实现 → CI 修复 → Release 校验 → 关 Issue | `references/`、`agents/openai.yaml` |
| [`resumable-background-job`](skills/resumable-background-job/SKILL.md) | 开发与工程交付 | 将长耗时本地批处理任务改造为可断点续跑、带进度快照和健康检查的后台进程 | `scripts/`（含单测）、`references/`、`agents/openai.yaml` |
| [`collaborative-research`](skills/collaborative-research/SKILL.md) | 研究与学术汇报 | 多阶段研究、论文复现、实验或证据综合：先定协议与门槛，再保存可复核结论 | `agents/openai.yaml` |
| [`research-talk-video`](skills/research-talk-video/SKILL.md) | 研究与学术汇报 | 研究讲演与技术演示的口播稿润色及旁白驱动成片，涵盖画面编排与片头片尾 | `scripts/render_outro.py`、`references/`、`docs/`、`agents/openai.yaml` |
| [`cufe-slides`](skills/cufe-slides/SKILL.md) | 研究与学术汇报 | 使用中央财经大学 CUFE LaTeX Beamer 模板创建、编辑与编译中文学术幻灯片 | `scripts/`、`assets/`、`references/`、`agents/openai.yaml` |
| [`institutional-doc-design`](skills/institutional-doc-design/SKILL.md) | 研究与文档排印 | 去除 AI Markdown 列表腔，按五大权威机构体系改写并导出打印级 HTML / A4 PDF | `scripts/`、`assets/`、`references/`、`agents/openai.yaml` |
| [`obsidian-3d-editorial`](skills/obsidian-3d-editorial/SKILL.md) | 视觉与 3D 设计 | 黑曜石 3D 工业建模与暗黑编辑排印体系：Blender Cycles 场景脚本、AI 底图提示词与高反差衬线封面合成 | `scripts/`（含单测）、`assets/`、`references/`、`agents/openai.yaml` |
| [`ui-flow-polish`](skills/ui-flow-polish/README.md) | 界面与交互设计 | 精修 Web 与 App 的排版、图表和交互动效，验证详情往返、键盘焦点与减弱动态效果 | [技能入口](skills/ui-flow-polish/SKILL.md)、[三组实测](skills/ui-flow-polish/examples/README.md)、浏览器检查脚本 |
| [`juya-daily-briefing`](skills/juya-daily-briefing/SKILL.md) | 信息跟踪 | 检查橘鸦 Juya AI 早报文字版更新，按期号去重、核对原始来源并生成中文精选 | 纯指令 Skill |

---

## 独立维护的旗舰 Skill 仓库（2 个）

以下两个 Skill 因迭代节奏较独立或包含完整评测集与校验工具，保留在各自独立仓库中，同时已纳入本仓库的 Marketplace 索引：

| 仓库 | 适用场景 | 独立维护原因 |
| --- | --- | --- |
| [academic-less-ai-tone](https://github.com/LeoAndJellyfish/academic-less-ai-tone) | 中文学术论文、研究报告、讲座逐字稿及幻灯片的去 AI 味证据核对与润色 | 独立版本发布线（V26）、校验脚本与 `SHA256SUMS` 校验清单 |
| [ted-pre-master](https://github.com/LeoAndJellyfish/ted-pre-master) | 依据 TED 一手资料创作、修订与排练以观点为中心的中文演讲稿 | 内含完整的 `evaluation/` 评测集、单元测试、发布打包器与跨平台 CI |

---

## 安装方式

### 方式一：通过 Claude Code Plugin Marketplace 按需安装（含独立仓库）

在 Claude Code 中添加本仓库作为市场源，即可按需挑选安装仓内或独立旗舰 Skill：

```text
/plugin marketplace add LeoAndJellyfish/agent-skills
/plugin install research-talk-video@leoandjellyfish-agent-skills
```

### 方式二：手动复制到通用技能目录（Codex / Claude Code / Gemini CLI / OpenCode）

克隆本仓库后，从 [`skills/`](skills/) 中挑选所需目录复制到对应客户端的技能目录（保持目录名不变，确保目录下直接包含 `SKILL.md`）：

```sh
git clone https://github.com/LeoAndJellyfish/agent-skills.git
```

| 工具 | 用户级目录 | 项目级目录 | 官方文档 |
| --- | --- | --- | --- |
| Codex | `~/.agents/skills/` | `.agents/skills/` | [Codex Skills](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` | [Claude Code Skills](https://code.claude.com/docs/en/skills#choose-where-skills-load) |
| Gemini CLI | `~/.agents/skills/` | `.agents/skills/` | [Gemini CLI Skills](https://geminicli.com/docs/cli/skills/#discovery-tiers) |
| OpenCode | `~/.agents/skills/` | `.agents/skills/` | [OpenCode Skills](https://opencode.ai/docs/skills) |

安装完成后，在对话中按工具约定调用即可（例如 Codex 中使用 `$research-talk-video`，Claude Code 中使用 `/research-talk-video`）。

---

## 仓库结构与本地校验

```text
agent-skills/
├── .claude-plugin/
│   └── marketplace.json           # 统一索引（10 个仓内 Skill + 2 个独立旗舰仓）
├── .github/
│   └── workflows/
│       └── validate-skills.yml    # CI：规范校验与脚本单元测试
├── scripts/
│   └── validate_skills.py         # 零依赖 Skill 规范与索引一致性校验脚本
├── skills/
│   ├── collaborative-development/
│   ├── collaborative-research/
│   ├── cufe-slides/
│   ├── github-issue-to-release/
│   ├── institutional-doc-design/
│   ├── juya-daily-briefing/
│   ├── obsidian-3d-editorial/
│   ├── research-talk-video/
│   ├── resumable-background-job/
│   └── ui-flow-polish/
├── AGENTS.md
├── LICENSE
└── README.md
```

本地修改后可运行：

```sh
python scripts/validate_skills.py
python -m unittest discover -s skills/resumable-background-job/scripts -p "test_*.py" -v
python -m unittest discover -s skills/institutional-doc-design/scripts -p "test_*.py" -v
python -m unittest discover -s skills/obsidian-3d-editorial/scripts -p "test_*.py" -v
```

---

## 许可与致谢

- 本仓库整体采用 [MIT License](LICENSE) 开源。
- [`skills/cufe-slides/assets/upstream/`](skills/cufe-slides/assets/upstream/) 保留了上游中央财经大学 LaTeX Beamer 模板原始资源，详细来源与致谢见 [`skills/cufe-slides/references/upstream.md`](skills/cufe-slides/references/upstream.md)。
- [`skills/research-talk-video/`](skills/research-talk-video/README.md) 的讲解与画面节奏设计参考了 Apple Developer 技术讲座《Design for touch on Mac》。
- [`skills/obsidian-3d-editorial/`](skills/obsidian-3d-editorial/SKILL.md) 的暗黑 3D 硬件质感与编辑排印体系提炼自 Resend（含 Resend Forge）的视觉设计语言。

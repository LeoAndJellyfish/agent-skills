# AGENTS.md

本仓库是 `LeoAndJellyfish` 维护的 AI Agent Skills 汇总仓库与统一索引，遵循 [Agent Skills 开放规范](https://agentskills.io/specification)。

## 仓库结构

- `skills/<skill-name>/`：仓内维护的独立技能目录，每个目录必须直接包含 `SKILL.md`。
- `.claude-plugin/marketplace.json`：统一插件市场索引，包含仓内全部技能与外部独立旗舰技能仓库。
- `scripts/validate_skills.py`：零依赖 Python 校验脚本，验证技能结构、Frontmatter、相对链接、脚本语法与索引一致性。
- `.github/workflows/validate-skills.yml`：自动执行校验与单元测试的 CI 工作流。

## 单个 Skill 规范

1. **目录与名称**：目录名 `<skill-name>` 与 `SKILL.md` Frontmatter 中的 `name` 必须完全一致，仅使用小写字母、数字和连字符（`^[a-z0-9]+(?:-[a-z0-9]+)*$`），长度不超过 64 个字符。
2. **描述质量**：`description` 须在 1024 字符以内，清晰写明能力范围（WHAT）、触发时机（WHEN）及常见关键词。
3. **正文控长与分层**：`SKILL.md` 控制在 500 行以内（建议超过 200 行即拆分）；详细参考放 `references/`，可执行脚本放 `scripts/`，模板与静态资源放 `assets/`。
4. **保持仓库洁净**：禁止提交 `__pycache__/`、`*.pyc`、本地状态文件、密钥或个人隐私信息。

## 新增或更新 Skill 的流程

1. 在 `skills/<skill-name>/` 下创建或修改 `SKILL.md` 与附属文件。
2. 同步更新 `.claude-plugin/marketplace.json` 和根 `README.md` 中的导航表格。
3. 运行本地校验与测试，确认全部通过后再提交：
   ```sh
   python scripts/validate_skills.py
   python -m unittest discover -s skills/resumable-background-job/scripts -p "test_*.py" -v
   ```

# Repository-Specific Protocol (`AGENTS.md`)

## 1. Repository Map

- `00-inbox/` — 低摩擦原始闪念、待探索问题卡片（`SPARK-xxx-*.md`）
- `01-journeys/` — 纵向全链路推演录：从念头/需求点 → 场景 → 架构 → 工程化 → 决策验证（`J-xxx-*.md`）
- `02-field-notes/` — 实战一手经验切片：
  - `wins/`（`WIN-xxx-*.md` 正面有效实践）
  - `pitfalls/`（`PIT-xxx-*.md` 踩坑复盘）
  - `discoveries/`（`DISC-xxx-*.md` 模型能力边界与新发现）
- `03-knowledge-base/` — 横向体系化知识库：
  - `01-scenarios/`（场景拆解与适用边界）
  - `02-architecture/`（认知拓扑、记忆与规划架构）
  - `03-engineering/`（Context 工程、ACI 工具接口、容错状态机、沙箱、Eval）
  - `04-decisions/`（`ADR-xxx-*.md` 架构与工程决策记录）
  - `05-best-practices/`（`BP-xxx-*.md` 经实战验证的最佳实践与反模式）
- `templates/` — 慢思考写作脚手架模板
- `scripts/kb.py` & `tests/test_kb.py` — 零外部依赖知识库 CLI 引擎（检索、原子入库、自动索引与四层安全脱敏门禁）及单元测试
- `skills/agent-kb/` — 跨项目全局捕获与查询 Skill（通过 `kb.py install-skill` 挂载至本机全局）
- `.vitepress/` & `.github/workflows/` — 静态网站自动导航配置、40 位 SHA 锁定的 CI 验证与 GitHub Pages 部署流水线

## 2. Environment & Fast Verification Commands

- **Path Warning**: 工作区路径包含空格与中文字符（`~/WorkSpace/慢慢思考agent 开发与设计`），所有 Shell 命令引用路径时必须加双引号 `"`。
- **Non-login Subshell PATH**:
  ```bash
  export PATH="/opt/homebrew/bin:$HOME/.local/bin:$PATH"
  ```
- **Unit Tests**: `python3 -m unittest discover -s tests -v`
- **Four-Layer Security & Integrity Gate**: `python3 scripts/kb.py verify`
- **Search / Ingest / Reindex**: `python3 scripts/kb.py search "<kw>"` · `python3 scripts/kb.py reindex`
- **Local Website Dev Server**: `npm run docs:dev`
- **Static Site Build & Link Check**: `npm run docs:build`

## 3. Domain & Authoring Conventions

- **纯标准 Markdown 优先**：所有笔记保持标准 GitHub Flavored Markdown，确保在 GitHub、Obsidian、VS Code 与 VitePress 网站四端同时可读，跨目录引用统一使用带 `.md` 后缀的相对路径（如 `../02-field-notes/pitfalls/PIT-001-xxx.md`）。
- **辅助用户慢思考的协作原则**：
  1. 当用户口述一段散乱经验、报错或新点子时，先帮其追问或补齐 **「触发场景约束 → 反事实对比（不这么做会怎样/什么条件下失效） → 共性抽象」**，再归档至对应目录并同步更新该目录 `README.md` 与根 `STATUS.md`。
  2. **绝不删除被推翻的历史决策**：若某项 `ADR` 或 `Journey` 结论在后续实践中被证伪，原地将其状态更新为 `Superseded by ADR-xxx` 并补充失效条件，保留完整认知演进链。
  3. 侧边栏由 `.vitepress/config.mts` 自动扫描目录生成，新增笔记只需保证文件首行有 `# 一级标题`，无需手动修改 VitePress 配置。

# Repository-Specific Protocol (`AGENTS.md`)

## 1. Repository Map

- `00-inbox/` — 原始闪念与待探索问题卡片（`SPARK-xxx-*.md`）
- `01-journeys/` — 纵向全链路推演录：念头 → 场景 → 架构 → 工程化落地 → 拍板决策 → 实战反馈（`J-xxx-*.md`）
- `02-field-notes/` — 实战一手经验三子池：
  - `wins/`（`WIN-xxx-*.md` 正面有效实践）
  - `pitfalls/`（`PIT-xxx-*.md` 踩坑复盘）
  - `discoveries/`（`DISC-xxx-*.md` 模型能力边界与新发现）
- `03-knowledge-base/` — 横向体系化知识库：
  - `01-scenarios/`（`SCEN-xxx-*.md` 场景拆解与适用边界）
  - `02-architecture/`（`ARCH-xxx-*.md` 认知拓扑、记忆与规划架构）
  - `03-engineering/`（`ENG-xxx-*.md` Context 工程、ACI 工具接口、容错状态机、沙箱、Eval）
  - `04-decisions/`（`ADR-xxx-*.md` 架构与工程决策记录）
  - `05-best-practices/`（`BP-xxx-*.md` 经实战验证的最佳实践与反模式）
- `templates/` — 8 套带标准 YAML Frontmatter 的慢思考写作模板
- `scripts/kb.py` & `tests/test_kb.py` — 零外部依赖知识库 CLI 引擎（中英混合检索、原子入库、状态演进、双向反向链接与四层安全脱敏门禁）及单测套件
- `skills/agent-kb/` — 跨项目全局捕获与查询 Skill（通过 `kb.py install-skill` 挂载至本机全局）
- `.vitepress/` & `.github/workflows/` — 静态网站自动导航、全量 40 位 SHA 锁定 CI 与 GitHub Pages 部署流水线

## 2. Environment & Fast Verification Commands

- **Path Warning**: 工作区路径包含空格与中文字符（`~/WorkSpace/慢慢思考agent 开发与设计`），Shell 命令引用路径必须加双引号 `"`。
- **Non-login Subshell PATH**:
  ```bash
  export PATH="/opt/homebrew/bin:$HOME/.local/bin:$PATH"
  ```
- **Unit Tests**: `python3 -m unittest discover -s tests -v`
- **Four-Layer Security & Integrity Gate**: `python3 scripts/kb.py verify`
- **Search / Ingest / Update / Supersede / Reindex**:
  - `python3 scripts/kb.py search "<关键词>"`
  - `python3 scripts/kb.py ingest --input <draft.json> [--commit]`
  - `python3 scripts/kb.py update --id <ID> --status "<状态>" [--add-related <IDs>] [--commit]`
  - `python3 scripts/kb.py supersede --id <OLD_ID> --by <NEW_ID> --reason "<原因>" [--commit]`
  - `python3 scripts/kb.py stats` · `python3 scripts/kb.py backup`
  - `python3 scripts/kb.py reindex`
- **Deterministic Site Build & Built HTML Link Audit**: `npm run docs:build && python3 scripts/kb.py verify --check-dist`

## 3. Domain & Authoring Conventions

- **结构化 Markdown 事实源**：所有知识卡顶部必须包含标准 YAML Frontmatter，正文以 `# <ID>：<标题>` 开头，跨目录引用统一使用带 `.md` 后缀的相对路径（例如根级引用 `./02-field-notes/pitfalls/PIT-001-raw-tool-output-bloats-context.md`）。切勿手工编辑 `README.md` / `STATUS.md` 中的 `<!-- KB-AUTO-INDEX -->` 自动索引区，统一由 `kb.py` 维护。
- **辅助用户慢思考与安全沉淀原则**：
  1. 写入前先调 `kb.py search` 检查历史关联，剥离私有路径、密钥与内网地址，补齐 **「触发场景约束 → 根因与共性抽象 → 通用解法 → 失效边界」**，优先通过 `kb.py ingest` / `kb.py update` 原子化入库。
  2. **绝不删除被推翻的历史决策**：旧 `ADR` 或 `Journey` 被后续实践证伪时，使用 `kb.py supersede` 原地标记为 `Superseded by <NEW_ID>` 并保留失效原因与认知演进链。

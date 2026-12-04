---
id: "ADR-002"
type: "ADR"
title: "采用「零依赖 CLI 引擎 + 四重安全脱敏门禁 + 预览后推送」支撑跨项目经验沉淀"
date: "2026-12-05"
status: "Accepted"
domains: ["工程化设计", "安全与隐私边界", "ACI 工具设计"]
tags: ["cross-project-skill", "secret-scanning", "atomic-ingest", "markdown-sot"]
related: ["BP-001", "BP-002", "PIT-002"]
---

# ADR-002：采用「零依赖 CLI 引擎 + 四重安全脱敏门禁 + 预览后推送」支撑跨项目经验沉淀

- **日期**：2026-12-05
- **类型**：`ADR`
- **状态**：`Accepted`
- **所属领域**：`工程化设计` · `安全与隐私边界` · `ACI 工具设计`
- **关联脉络**：[BP-001](../05-best-practices/BP-001-aci-tool-output-snr.md) · [BP-002](../05-best-practices/BP-002-github-actions-supply-chain-hardening.md) · [PIT-002](../../02-field-notes/pitfalls/PIT-002-vitepress-inline-code-vue-mustache-collision.md)

---
## 1. 决策背景与核心矛盾（Context & Tension）

当我们在其他业务仓库（含私有项目）开发中随时触发全局 Skill 向本公开知识库补充经验时，面临三重核心矛盾：
1. **低摩擦随手记 vs 公开仓库防泄密**：原始报错与调试上下文极易夹带 API Key、内网 IP 或本机用户名路径，若直接写入并自动推送到公开 GitHub Pages 会造成严重泄密；
2. **跨项目低上下文开销 vs 目录索引一致性**：让异地 Agent 每次手读多个目录计数编号、手改 `README.md` 表格，既浪费大量上下文 Token 又极易改坏格式；
3. **跨语言环境通用性**：其他项目可能处于 Go/Rust/Node 或锁死的 Python `.venv` 环境，知识库工具不能依赖第三方库。

---

## 2. 备选方案评估（Considered Options）

1. **让全局 Skill 直接跨目录手写 Markdown 并手工维护索引**：零开发成本，但编号易冲突、缺乏强制脱敏校验且消耗大量读取 Token（放弃）。
2. **引入外部数据库或重型后端服务**：检索强，但破坏了纯 Git + Markdown 多端可读的极简性（放弃）。
3. **纯 Markdown 事实源 + 标准库 `scripts/kb.py` 引擎 + 本地校验 Commit 后人工确认再 Push**：兼顾零依赖、原子入库、强制防泄密门禁与公网发布安全（采纳）。

---

## 3. 最终决策内容（Decision）

1. **统一结构化入口**：提供纯 Python 标准库编写的 `scripts/kb.py`（`search` / `ingest` / `supersede` / `reindex` / `verify` / `sync`），自动完成唯一编号分配、目录 `README.md` 与 `STATUS.md` 索引刷新及 `.vitepress/kb-index.json` 生成。
2. **四重确定性失败闭合（Fail-Closed）门禁**：任何写入与提交前自动执行 Actions SHA 审计、敏感凭据/内网 IP/本机路径扫描、慢思考必填章节校验与死链检查，任一失败自动回滚。
3. **两阶段发布策略**：跨项目 Skill 默认完成「检索关联 -> 泛化脱敏 -> 本地入库校验 + `git commit`」，向用户展示脱敏摘要并获确认后再执行 `kb.py sync` 推送公网。

---

## 4. 后果与代价（Consequences & Trade-offs）

- **正面收益**：在任意项目触发沉淀只需 1 次轻量检索 + 1 次 JSON 原子入库，Token 开销极低，且从机制上杜绝了把私有项目敏感信息误推到公开网站。
- **主动承担的代价**：每篇知识卡片需维护轻量 YAML Frontmatter，且公网发布多保留一步轻量人工确认。

---

## 5. 重审与推翻条件（Revisit / Falsification Triggers）

- 当知识库规模超过 `500+` 篇导致全文线性扫描耗时明显上升时，可在 `.vitepress/` 缓存层按需引入本地 SQLite FTS5 / 向量索引加速检索（仍保持 Markdown 为唯一事实源）。

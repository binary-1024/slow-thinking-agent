# 思考与知识沉淀看板 (`STATUS.md`)

> 记录当前正在推进的思考主线、待验证的工程假设以及最近的知识库演进状态。

---

## 1. 当前仓库基线

- **仓库阶段**：`v0.2` 知识库引擎化与安全门禁基线（双轴 Markdown + `scripts/kb.py` 零依赖 CLI 引擎 + 四重防泄密/Actions SHA 安全门禁 + 全局跨项目 `agent-kb` Skill + GitHub Pages 自动建站）
- **线上站点**：https://binary-1024.github.io/slow-thinking-agent/
- **远端仓库**：https://github.com/binary-1024/slow-thinking-agent

---

## 2. 知识库实时全景与最近沉淀（由 `kb.py reindex` 自动维护）

<!-- KB-AUTO-INDEX:START -->
- **当前沉淀总量**：共 **8** 篇（💡 闪念 `1` · 🧭 推演 `1` · ✅ 好经验 `0` · 🪤 踩坑 `2` · 🔭 新发现 `0` · ⚖️ 决策 `2` · 🏆 最佳实践 `2`）

| 编号 | 类型 | 标题 | 状态 | 更新日期 |
| :--- | :--- | :--- | :--- | :--- |
| [SPARK-001](./00-inbox/SPARK-001-context-rot-in-long-loops.md) | `SPARK` | 为什么 Agent 调了十几次工具后开始胡言乱语、忘记最初目标？ | `Promoted to J-001` | 2026-12-05 |
| [PIT-002](./02-field-notes/pitfalls/PIT-002-vitepress-inline-code-vue-mustache-collision.md) | `PITFALL` | VitePress 将行内代码中的双花括号模板误解析为 Vue 表达式导致构建崩溃 | `Verified` | 2026-12-05 |
| [PIT-001](./02-field-notes/pitfalls/PIT-001-raw-tool-output-bloats-context.md) | `PITFALL` | 全量保留原始 Tool JSON 输出导致注意力塌缩与幻觉重试 | `Verified` | 2026-12-05 |
| [J-001](./01-journeys/J-001-long-horizon-context-snr.md) | `JOURNEY` | 长周期工具调用 Agent 的上下文抗稀释推演 | `已沉淀` | 2026-12-05 |
| [BP-002](./03-knowledge-base/05-best-practices/BP-002-github-actions-supply-chain-hardening.md) | `BP` | GitHub Actions 供应链与自动化流水线安全基线准则 | `实战反复验证` | 2026-12-05 |
| [BP-001](./03-knowledge-base/05-best-practices/BP-001-aci-tool-output-snr.md) | `BP` | ACI（Agent-Computer Interface）工具返回值与报错信息的信噪比设计准则 | `实战反复验证` | 2026-12-05 |
| [ADR-002](./03-knowledge-base/04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md) | `ADR` | 采用「零依赖 CLI 引擎 + 四重安全脱敏门禁 + 预览后推送」支撑跨项目经验沉淀 | `Accepted` | 2026-12-05 |
| [ADR-001](./03-knowledge-base/04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md) | `ADR` | 采用「工作记忆摘要锚点 + 大体积工具输出落盘引用」双层上下文策略 | `Accepted` | 2026-12-05 |
<!-- KB-AUTO-INDEX:END -->

---

## 3. 待探索主题池（Backlog）

- `【待补】` **场景边界**：什么任务适合 Single-Agent Loop，什么任务必须拆分为 Workflow 或 Multi-Agent？
- `【待补】` **工程化**：Agent 评估体系（Eval）如何从 0 到 1 用最小成本冷启动，避免靠“体感调优”？
- `【待补】` **可靠性**：工具执行副作用（写库、调外部 API、改文件）的幂等、回滚与人工确认（HITL）分级设计。

---

## 4. 最近沉淀记录（Changelog）

- **2026-12-05**：初始化仓库双轴目录、4 套慢思考模板，并建立 `SPARK-001 -> J-001 -> PIT-001 -> ADR-001 -> BP-001` 完整贯通示例。

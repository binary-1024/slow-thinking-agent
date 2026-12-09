# ⚖️ 04-decisions：决策与实践（ADR）

> **记录每一个关键十字路口的取舍（Architecture & Engineering Decision Records）。**
> 模板：[adr-decision.md](../../templates/adr-decision.md)

---

## 决策管理原则

- **没有银弹，只有权衡（Trade-off）**：每份 ADR 必须诚实写明**选了什么、放弃了什么、付出了什么代价**。
- **可证伪与演进留痕**：写明「当未来模型能力或业务规模发生什么变化时，本决策应当被重审或推翻」。旧决策失效时标记为 `Superseded`，保留历史思考链。

---

## ADR 索引

<!-- KB-AUTO-INDEX:START -->
| 编号 | 主题 | 状态 | 日期 | 双向关联脉络 |
| :--- | :--- | :--- | :--- | :--- |
| [ADR-001](./ADR-001-tiered-tool-output-and-state-anchor.md) | 采用「工作记忆摘要锚点 + 大体积工具输出落盘引用」双层上下文策略 | `Accepted` | 2026-12-05 | [J-001](../../01-journeys/J-001-long-horizon-context-snr.md) · [PIT-001](../../02-field-notes/pitfalls/PIT-001-raw-tool-output-bloats-context.md) · [BP-001](../05-best-practices/BP-001-aci-tool-output-snr.md) |
| [ADR-002](./ADR-002-cross-project-kb-engine-and-gated-sync.md) | 采用「零依赖 CLI 引擎 + 四重安全脱敏门禁 + 预览后推送」支撑跨项目经验沉淀 | `Accepted` | 2026-12-05 | [BP-001](../05-best-practices/BP-001-aci-tool-output-snr.md) · [BP-002](../05-best-practices/BP-002-github-actions-supply-chain-hardening.md) · [PIT-002](../../02-field-notes/pitfalls/PIT-002-vitepress-inline-code-vue-mustache-collision.md) · [ADR-003](./ADR-003-asymmetric-witness-vs-universal-cutset-gate-for-negative-verdict.md) · [PIT-003](../../02-field-notes/pitfalls/PIT-003-portable-skill-host-leak-and-monorepo-calibration.md) · [WIN-001](../../02-field-notes/wins/WIN-001-cartographer-plus-paired-audit-uncovers-stateful-bugs.md) |
| [ADR-003](./ADR-003-asymmetric-witness-vs-universal-cutset-gate-for-negative-verdict.md) | 采用「零轮次组件耦合割集 + 机械支配防伪 + 完备度门控导出」消解验证类 Agent 的假阴性与未决雪崩悖论 | `Accepted` | 2026-12-09 | [WIN-001](../../02-field-notes/wins/WIN-001-cartographer-plus-paired-audit-uncovers-stateful-bugs.md) · [ADR-002](./ADR-002-cross-project-kb-engine-and-gated-sync.md) · [PIT-004](../../02-field-notes/pitfalls/PIT-004-cross-layer-dialect-antinomy-and-heuristic-hard-gate-traps.md) |
<!-- KB-AUTO-INDEX:END -->

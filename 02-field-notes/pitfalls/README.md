# 🪤 踩坑实录（Pitfalls）

> 踩过的坑是最昂贵的学费。这里记录每一次翻车现场、触发前置条件、深层根因与通用防坑手段。
> 模板：[field-note.md](../../templates/field-note.md)

---

## 踩坑索引

<!-- KB-AUTO-INDEX:START -->
- [PIT-001：全量保留原始 Tool JSON 输出导致注意力塌缩与幻觉重试](./PIT-001-raw-tool-output-bloats-context.md)（`Verified` · ACI 工具设计 / Context 工程 · 2026-12-05 · 关联 [J-001](../../01-journeys/J-001-long-horizon-context-snr.md) / [ADR-001](../../03-knowledge-base/04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md) / [BP-001](../../03-knowledge-base/05-best-practices/BP-001-aci-tool-output-snr.md)）
- [PIT-002：VitePress 将行内代码中的双花括号模板误解析为 Vue 表达式导致构建崩溃](./PIT-002-vitepress-inline-code-vue-mustache-collision.md)（`Verified` · 工程化设计 / 知识库基础设施 · 2026-12-05 · 关联 [BP-002](../../03-knowledge-base/05-best-practices/BP-002-github-actions-supply-chain-hardening.md) / [ADR-002](../../03-knowledge-base/04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md)）
- [PIT-003：跨宿主便携 Skill 落地大型仓库时的「家目录沙盒越界崩溃 + 归档与机器契约雪崩误报」陷阱](./PIT-003-portable-skill-host-leak-and-monorepo-calibration.md)（`Verified` · ACI 工具设计 / 工程化与可观测性 / 评测与基准 · 2026-12-06 · 关联 [ADR-002](../../03-knowledge-base/04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md) / [PIT-005](./PIT-005-mid-session-skill-pivot-blindspot-and-metric-report-drift.md) / [WIN-001](../wins/WIN-001-cartographer-plus-paired-audit-uncovers-stateful-bugs.md)）
- [PIT-004：证据锁定型 Agent 跨层演进中的「探针合成注释与去注释防伪门禁互锁 + 低熵启发式越权硬拦」陷阱](./PIT-004-cross-layer-dialect-antinomy-and-heuristic-hard-gate-traps.md)（`Verified` · ACI 工具设计 / Agent 架构与控制流 / 评测与质量保障 · 2026-12-09 · 关联 [ADR-003](../../03-knowledge-base/04-decisions/ADR-003-asymmetric-witness-vs-universal-cutset-gate-for-negative-verdict.md) / [WIN-001](../wins/WIN-001-cartographer-plus-paired-audit-uncovers-stateful-bugs.md) / [BP-001](../../03-knowledge-base/05-best-practices/BP-001-aci-tool-output-snr.md) / [PIT-005](./PIT-005-mid-session-skill-pivot-blindspot-and-metric-report-drift.md)）
- [PIT-005：长会话跨阶段转场漏挂载根因技能与评测报表「展示态尾差 + 极性标签后缀碰撞」陷阱](./PIT-005-mid-session-skill-pivot-blindspot-and-metric-report-drift.md)（`Verified` · Context 工程 / 评估与基准 / Agent 架构 · 2026-12-11 · 关联 [PIT-003](./PIT-003-portable-skill-host-leak-and-monorepo-calibration.md) / [PIT-004](./PIT-004-cross-layer-dialect-antinomy-and-heuristic-hard-gate-traps.md)）
<!-- KB-AUTO-INDEX:END -->

# 🏆 05-best-practices：最佳实践与反模式

> **经历过真实踩坑与对比验证后，提炼出的高确定性行动准则（Do's, Don'ts & Checklists）。**
> 模板：[best-practice.md](../../templates/best-practice.md)

---

## 准入标准

一条经验只有满足以下条件才进入本目录：
1. 有真实的正面案例（`wins`）或反面教训（`pitfalls`）支撑，而非道听途说的口号；
2. 明确划定了**适用边界**（在什么情况下有效，什么情况下不适用）；
3. 具备可直接对照检查的 **Checklist**。

---

## 最佳实践索引

<!-- KB-AUTO-INDEX:START -->
- [BP-001：ACI（Agent-Computer Interface）工具返回值与报错信息的信噪比设计准则](./BP-001-aci-tool-output-snr.md)（`实战反复验证` · ACI 工具设计 / Context 工程 · 2026-12-05 · 关联 [J-001](../../01-journeys/J-001-long-horizon-context-snr.md) / [PIT-001](../../02-field-notes/pitfalls/PIT-001-raw-tool-output-bloats-context.md) / [ADR-001](../04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md) / [ADR-002](../04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md) / [PIT-004](../../02-field-notes/pitfalls/PIT-004-cross-layer-dialect-antinomy-and-heuristic-hard-gate-traps.md)）
- [BP-002：GitHub Actions 供应链与自动化流水线安全基线准则](./BP-002-github-actions-supply-chain-hardening.md)（`实战反复验证` · 工程化设计 / CI/CD 供应链安全 · 2026-12-05 · 关联 [ADR-002](../04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md) / [PIT-002](../../02-field-notes/pitfalls/PIT-002-vitepress-inline-code-vue-mustache-collision.md)）
<!-- KB-AUTO-INDEX:END -->

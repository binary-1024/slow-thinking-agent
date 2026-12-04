# 🪤 踩坑实录（Pitfalls）

> 踩过的坑是最昂贵的学费。这里记录每一次翻车现场、触发前置条件、深层根因与通用防坑手段。
> 模板：[field-note.md](../../templates/field-note.md)

---

## 踩坑索引

<!-- KB-AUTO-INDEX:START -->
- [PIT-001：全量保留原始 Tool JSON 输出导致注意力塌缩与幻觉重试](./PIT-001-raw-tool-output-bloats-context.md)（`Verified` · ACI 工具设计 / Context 工程 · 2026-12-05 · 关联 [J-001](../../01-journeys/J-001-long-horizon-context-snr.md) / [ADR-001](../../03-knowledge-base/04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md) / [BP-001](../../03-knowledge-base/05-best-practices/BP-001-aci-tool-output-snr.md)）
- [PIT-002：VitePress 将行内代码中的双花括号模板误解析为 Vue 表达式导致构建崩溃](./PIT-002-vitepress-inline-code-vue-mustache-collision.md)（`Verified` · 工程化设计 / 知识库基础设施 · 2026-12-05 · 关联 [BP-002](../../03-knowledge-base/05-best-practices/BP-002-github-actions-supply-chain-hardening.md) / [ADR-002](../../03-knowledge-base/04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md)）
<!-- KB-AUTO-INDEX:END -->

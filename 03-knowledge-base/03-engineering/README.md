# ⚙️ 03-engineering：工程化设计

> **决定一个 Agent 是「惊艳的 Demo」还是「可靠的生产系统」，90% 取决于这一层。**
> 模板：[engineering.md](../../templates/engineering.md)（卡片前缀 `ENG-xxx`）

---

## 核心工程支柱

1. **Context Engineering（上下文工程）**：系统提示词分层、动态按需注入（Progressive Disclosure / Skills）、历史轨迹压缩与防腐败（Context Rot 防治）。
2. **ACI（Agent-Computer Interface 工具接口设计）**：工具粒度拆分、参数防呆约束、高信噪比返回值裁剪、可自愈的报错提示（Actionable Error Messages）。
3. **Runtime & State Reliability（运行时与可靠性）**：确定性状态机兜底、幂等重试、死循环检测与熔断、沙箱权限边界、断点续跑。
4. **Eval & Observability（评测与可观测性）**：全链路 Trace 采集、线上 Badcase 回流、分层评测集（单步工具选择评测 vs 端到端任务评测）。

---

## 已沉淀专题

<!-- KB-AUTO-INDEX:START -->
- *（暂无 `ENG-xxx` 条目，可通过全局 `agent-kb` Skill 或 `scripts/kb.py ingest` 自动入库）*
<!-- KB-AUTO-INDEX:END -->

- 跨域延伸阅读：
  - [BP-001：ACI 工具返回值与报错信息的信噪比设计准则](../05-best-practices/BP-001-aci-tool-output-snr.md)
  - [BP-002：GitHub Actions 供应链与自动化流水线安全基线准则](../05-best-practices/BP-002-github-actions-supply-chain-hardening.md)
  - [ADR-002：跨项目经验沉淀 CLI 引擎与四重门禁架构](../04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md)
  - [PIT-001：原始 Tool JSON 打爆上下文](../../02-field-notes/pitfalls/PIT-001-raw-tool-output-bloats-context.md) · [PIT-002：VitePress 行内双花括号编译冲突](../../02-field-notes/pitfalls/PIT-002-vitepress-inline-code-vue-mustache-collision.md)

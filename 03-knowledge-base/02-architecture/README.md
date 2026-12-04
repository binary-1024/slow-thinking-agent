# 🏗️ 02-architecture：架构设计

> **聚焦认知拓扑与控制流编排：用最简单的架构支撑刚好够用的自主性。**
> 模板：[architecture.md](../../templates/architecture.md)（卡片前缀 `ARCH-xxx`）

---

## 核心关注专题

- **控制流拓扑谱系**：Prompt Chaining ➔ Routing ➔ Parallelization ➔ Orchestrator-Workers ➔ Autonomous ReAct Loop（何时升维，何时降维？）
- **规划与慢思考机制**：Upfront Plan-and-Execute vs 边走边看动态重规划（Re-planning）、自我反思（Reflection / Critic）的收益边界
- **记忆与状态架构**：工作记忆（Working Context）、会话持久态（Checkpoint / State）、跨会话长期记忆（Episodic / Semantic / Procedural Memory）
- **多 Agent 协作与隔离**：Subagent 上下文隔离优势 vs 通信损耗、共享工作区冲突控制

---

## 已沉淀专题

<!-- KB-AUTO-INDEX:START -->
- *（暂无 `ARCH-xxx` 条目，可通过全局 `agent-kb` Skill 或 `scripts/kb.py ingest` 自动入库）*
<!-- KB-AUTO-INDEX:END -->

- 跨域延伸阅读：[J-001：长周期工具调用 Agent 的上下文抗稀释推演（Step 3 架构对比）](../../01-journeys/J-001-long-horizon-context-snr.md) · [ADR-001：双层上下文策略](../04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md)

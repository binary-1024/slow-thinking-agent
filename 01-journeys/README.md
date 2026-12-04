# 🧭 01-journeys：从念头到决策的全链路推演录

> **本仓库的灵魂模块：完整记录「一个念头 / 一个需求点，是如何一步一步做出思考与决策的」。**

新建推演时请复制模板：[journey-idea-to-decision.md](../templates/journey-idea-to-decision.md)。

---

## 为什么要写 Journey 而不是直接写结论？

在 Agent 开发中，脱离上下文的“结论”保质期很短（模型一升级、成本一变化，结论可能就变了）；但**推演的过程**——你如何界定场景边界、如何在确定性代码与自主循环间取舍、当时列了哪些备选方案、各自死穴是什么、用什么指标验证——是永不过时的工程内功。

每篇推演遵循 **6 阶慢思考闭环**：
1. **源起念头（Spark）** ➔ 2. **场景定界（Scenario）** ➔ 3. **架构推演（Architecture）** ➔ 4. **工程化落地（Engineering）** ➔ 5. **拍板决策与可证伪假设（Decision）** ➔ 6. **实战反馈与沉淀归档（Feedback & Distill，实测后用 `kb.py update` 回填）**

---

## 全案索引

<!-- KB-AUTO-INDEX:START -->
| 编号 | 主题 | 状态 | 日期 | 双向关联脉络 |
| :--- | :--- | :--- | :--- | :--- |
| [J-001](./J-001-long-horizon-context-snr.md) | 长周期工具调用 Agent 的上下文抗稀释推演 | `已沉淀` | 2026-12-05 | [SPARK-001](../00-inbox/SPARK-001-context-rot-in-long-loops.md) · [PIT-001](../02-field-notes/pitfalls/PIT-001-raw-tool-output-bloats-context.md) · [ADR-001](../03-knowledge-base/04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md) · [BP-001](../03-knowledge-base/05-best-practices/BP-001-aci-tool-output-snr.md) |
<!-- KB-AUTO-INDEX:END -->

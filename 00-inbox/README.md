# 💡 00-inbox：闪念捕手

> **低摩擦捕获一切尚未成型的念头、直觉疑问与现场灵感。**
> 只需口述一句话疑问给 `agent-kb` Skill（或基于模板 [spark.md](../templates/spark.md) 运行 `kb.py ingest`），即可生成标准 `SPARK-xxx` 卡片；等值得深挖时，再升级为 [`01-journeys`](../01-journeys/README.md) 全链路推演并用 `kb.py update --id SPARK-xxx --status "Promoted to J-xxx"` 标记流转。

---

## 记录原则

1. **快速入池**：命名格式为 `SPARK-编号-简短英文slug.md`，必填 `## 原始现象与直觉疑问`。
2. **保留原始问题感**：写清楚「是什么现象触发了这个念头？」以及「我直觉觉得哪里不对劲/有搞头？」。
3. **定期清理流转**（通过 `kb.py update` 更新状态）：
   - 升级深入推演 ➔ `Promoted to J-xxx`
   - 单点实战经验 ➔ 整理进 [`02-field-notes`](../02-field-notes/README.md)
   - 伪需求/已过时 ➔ `Archived`

---

## 闪念列表

<!-- KB-AUTO-INDEX:START -->
- [SPARK-001：为什么 Agent 调了十几次工具后开始胡言乱语、忘记最初目标？](./SPARK-001-context-rot-in-long-loops.md)（`Promoted to J-001` · Context 工程 · 2026-12-05 · 关联 [J-001](../01-journeys/J-001-long-horizon-context-snr.md)）
<!-- KB-AUTO-INDEX:END -->

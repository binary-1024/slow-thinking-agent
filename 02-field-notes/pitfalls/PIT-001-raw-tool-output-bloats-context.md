---
id: "PIT-001"
type: "PITFALL"
title: "全量保留原始 Tool JSON 输出导致注意力塌缩与幻觉重试"
date: "2026-12-05"
status: "Verified"
domains: ["ACI 工具设计", "Context 工程"]
tags: ["raw-json", "context-bloat", "lost-in-the-middle"]
related: ["J-001", "ADR-001", "BP-001"]
---

# PIT-001：全量保留原始 Tool JSON 输出导致注意力塌缩与幻觉重试

- **日期**：2026-12-05
- **类型**：`PITFALL`
- **状态**：`Verified`
- **所属领域**：`ACI 工具设计` · `Context 工程`
- **关联脉络**：[J-001](../../01-journeys/J-001-long-horizon-context-snr.md) · [ADR-001](../../03-knowledge-base/04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md) · [BP-001](../../03-knowledge-base/05-best-practices/BP-001-aci-tool-output-snr.md)

---

## 1. 现场还原（What Happened）

- **具体现象**：Agent 调用列表查询接口，后端一次性返回了包含 150 条记录、每条带 40 个冗余元数据字段的原始 JSON（约 `42KB`）。紧接着两轮之后，Agent 忘记了用户最开始要求的过滤条件，甚至编造了一个不存在的参数反复重试同一接口。
- **发现背景**：直接将面向前端/微服务的原始 REST API 包装成 Agent Tool，未做字段投影与长度门控。

---

## 2. 根因剖析与共性场景抽象（Root Cause & Abstraction）

- **直接原因**：单次工具返回塞入上万个无意义 UUID、时间戳和空字段 Token，瞬间淹没了前文几百 Token 的核心任务指令。
- **深层根因**：**把「给程序消费的 API（高吞吐、全字段）」直接当成了「给 LLM 消费的 ACI（高信噪比、语义紧凑）」**。Transformer 在超长低熵噪声中会出现明显的中间段注意力衰减（Lost in the Middle）。
- **共性场景抽象**：凡是将外部搜索、数据库查询、DOM 树抓取、构建日志等**输出体积不可控**的能力暴露给 Agent 时，若无输出塑形层，必现长程稳定性雪崩。

---

## 3. 通用解法 / 行动启示（Generalizable Solution）

1. **字段白名单投影**：ACI 封装层默认只返回决策必需的标识字段与摘要，剔除内部冗余元数据。
2. **Head + Tail 硬门控与落盘指针**：超过阈值时保留头部结构与尾部关键状态（对日志尤为重要），完整原始负载写入临时文件并返回路径供按需检索。
3. **自愈型错误提示**：参数校验失败时，返回简洁的合法枚举示例，而非原始序列化异常堆栈。

---

## 4. 验证对比（Before vs After）

- **改动前**：单次复杂任务平均堆积 `85K` 上下文 Token，15 轮后指令遵循率明显下滑。
- **改动后**：同类任务上下文稳定控制在 `18K` 以内，端到端一次通过率大幅提升且推理耗时显著下降。
- **后续流转**：已沉淀至 [ADR-001](../../03-knowledge-base/04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md) 与 [BP-001](../../03-knowledge-base/05-best-practices/BP-001-aci-tool-output-snr.md)。

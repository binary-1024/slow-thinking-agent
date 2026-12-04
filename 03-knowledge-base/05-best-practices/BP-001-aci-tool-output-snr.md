---
id: "BP-001"
type: "BP"
title: "ACI（Agent-Computer Interface）工具返回值与报错信息的信噪比设计准则"
date: "2026-12-05"
status: "实战反复验证"
domains: ["ACI 工具设计", "Context 工程"]
tags: ["aci", "tool-output-snr", "self-healing-errors"]
related: ["J-001", "PIT-001", "ADR-001"]
---

# BP-001：ACI（Agent-Computer Interface）工具返回值与报错信息的信噪比设计准则

- **日期**：2026-12-05
- **类型**：`BP`
- **状态**：`实战反复验证`
- **所属领域**：`ACI 工具设计` · `Context 工程`
- **关联脉络**：[J-001](../../01-journeys/J-001-long-horizon-context-snr.md) · [PIT-001](../../02-field-notes/pitfalls/PIT-001-raw-tool-output-bloats-context.md) · [ADR-001](../04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md)

---

## 1. 核心原则（一句话记住）

> **永远不要把面向机器微服务的高冗余 API 直接塞给 LLM；每一个进入上下文的 Token 都必须为下一步推理决策服务。**

---

## 2. 为什么要这么做？（Why It Matters）

违反该原则会导致上下文被大量无关元数据、HTML/DOM 噪音或冗长框架堆栈迅速填满，引发长链路下的**目标遗忘、幻觉参数构造与死循环重试**。

---

## 3. 正反模式对照（Do's vs Don'ts）

| ❌ 反模式（Anti-Pattern） | ✅ 最佳实践（Best Practice） |
| :--- | :--- |
| 直接把后端 ORM 实体或第三方原始大 JSON `JSON.stringify` 原样返回 | 只投影任务决策必需的语义字段，剔除内部流水号、空值与无关审计字段 |
| 命令输出 5,000 行日志全量入流，或粗暴只截取前 100 行（把末尾报错切掉了） | 超阈值时采用 **Head + Tail 截取**，将完整输出落盘并告知路径与行号读取方式 |
| 报错只抛 `Error: 400 Bad Request` 或百行底层堆栈 | 返回**可自愈报错**：「哪个参数非法 + 合法取值范围/格式示例 + 建议下一步动作」 |

---

## 4. 落地自检清单（Actionable Checklist）

在新增或审查任何一个 Agent Tool 时逐项核对：
- [ ] **上限保护**：极端输入下该工具最大可能返回多少字节？是否有硬截断与分页/落盘兜底？
- [ ] **尾部保留**：若输出是构建/测试/运行日志，截断时是否保留了最关键的末尾报错区？
- [ ] **盲测可理解性**：假设你自己只看工具名、参数 Schema 和报错文案（不看工具源码），能否一次猜对怎么正确调用和修复错误？

---

## 5. 适用边界与例外（Boundaries & Exceptions）

- **适用条件**：所有暴露给自主循环 Agent 调用的查询、搜索、文件读取、Shell 执行与外部集成工具。
- **例外情况**：确定性代码编排的纯后台 Pipeline（结果直接进下游代码解析、不进入 LLM Context）无需做语义裁剪。

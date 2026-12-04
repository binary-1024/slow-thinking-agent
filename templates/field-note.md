---
id: "PIT-XXX"
type: "PITFALL"
title: "【一句话点明现象与核心结论】"
date: "2026-12-05"
status: "Verified"
domains: ["工程化设计"]
tags: ["field-note"]
related: []
---

# PIT-XXX：【一句话点明现象与核心结论】

> 注：Frontmatter 中 `type` 按归属子目录严格填写大写枚举：`"WIN"`（放入 `wins/WIN-XXX-*.md`）、`"PITFALL"`（放入 `pitfalls/PIT-XXX-*.md`）或 `"DISCOVERY"`（放入 `discoveries/DISC-XXX-*.md`）。推荐优先使用 `kb.py ingest` 自动生成。

- **日期**：YYYY-MM-DD
- **类型**：`PITFALL`
- **状态**：`Verified`
- **所属领域**：`工程化设计`

---

## 1. 现场还原（What Happened）

- **具体现象**：当时观察到了什么结果、报错或反常行为？（附脱敏后的真实特征、输入输出对比或定量表现）
- **发现背景**：在什么模型、什么工具链、多大上下文或什么并发条件下触发的？

---

## 2. 根因剖析与共性场景抽象（Root Cause & Abstraction）

> 拒绝只打单点补丁：表面原因之下，本质触碰了 LLM 或 Agent 系统的哪条底层规律？

- **直接原因**：
- **深层根因**：
- **共性场景抽象**：以后凡是遇到「________」这类特征的场景，都会面临同样的风险/机会。

---

## 3. 通用解法 / 行动启示（Generalizable Solution）

- **具体改动动作**：
- **为什么这个解法是通用的（而非硬编码特判）**：
- **副作用或使用边界**：这个招式在什么情况下**不适用**？

---

## 4. 验证对比（Before vs After）

- **改动前**：
- **改动后**：
- **后续流转**：评估是否进一步提炼为 `03-knowledge-base` 中的 `ADR-XXX` 或 `BP-XXX`。

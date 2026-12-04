# ⚖️ 04-decisions：决策与实践（ADR）

> **记录每一个关键十字路口的取舍（Architecture & Engineering Decision Records）。**
> 模板：[adr-decision.md](../../templates/adr-decision.md)

---

## 决策管理原则

- **没有银弹，只有权衡（Trade-off）**：每份 ADR 必须诚实写明**选了什么、放弃了什么、付出了什么代价**。
- **可证伪与演进留痕**：写明「当未来模型能力或业务规模发生什么变化时，本决策应当被重审或推翻」。旧决策失效时标记为 `Superseded`，保留历史思考链。

---

## ADR 索引

| 编号 | 决策标题 | 状态 | 关联推演 |
| :--- | :--- | :--- | :--- |
| [ADR-001](./ADR-001-tiered-tool-output-and-state-anchor.md) | 采用「工作记忆摘要锚点 + 大体积工具输出落盘引用」双层上下文策略 | `Accepted` | [J-001](../../01-journeys/J-001-long-horizon-context-snr.md) |

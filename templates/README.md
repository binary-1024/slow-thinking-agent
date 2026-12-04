# 🛠️ 慢思考脚手架模板集

> 好的模板不是填八股文，而是在容易盲目开干的地方拉住你问出关键边界问题。
>
> **推荐使用姿势**：
> 1. **首选自动化入库**：在任意项目中唤醒全局 `agent-kb` Skill 或运行 `python3 scripts/kb.py ingest`，自动分配递增编号、生成合法 YAML Frontmatter、校验防泄密并刷新全局索引；
> 2. **手动复制写作**：若手动复制下方 `.md` 源码文件（注意在编辑器中连同顶部隐藏的 `--- ... ---` YAML Frontmatter 一起复制），写完后运行 `python3 scripts/kb.py reindex && python3 scripts/kb.py verify` 自动同步索引。

---

## 完整模板清单（覆盖全部 10 类知识卡）

| 模板文件 | 对应 `type` | 目标存放目录 | 核心用途 |
| :--- | :--- | :--- | :--- |
| [spark.md](./spark.md) | `SPARK` | [`00-inbox/`](../00-inbox/README.md) | 快速记下尚未成型的原始疑问、反常现象或睡前直觉 |
| [journey-idea-to-decision.md](./journey-idea-to-decision.md) | `JOURNEY` | [`01-journeys/`](../01-journeys/README.md) | 从一个念头/需求点出发，按 6 阶链路一步步推演到架构与工程决策 |
| [field-note.md](./field-note.md) | `WIN` / `PITFALL` / `DISCOVERY` | [`02-field-notes/wins/`](../02-field-notes/wins/README.md) · [`pitfalls/`](../02-field-notes/pitfalls/README.md) · [`discoveries/`](../02-field-notes/discoveries/README.md) | 复盘一次验证有效的好经验、踩坑实录或模型新发现 |
| [scenario.md](./scenario.md) | `SCENARIO` | [`03-knowledge-base/01-scenarios/`](../03-knowledge-base/01-scenarios/README.md) | 拆解某类业务场景特征、确定性代码 vs Agent 职责切分与验收标准 |
| [architecture.md](./architecture.md) | `ARCH` | [`03-knowledge-base/02-architecture/`](../03-knowledge-base/02-architecture/README.md) | 沉淀认知控制流拓扑、记忆分层、多 Agent 隔离与代价边界 |
| [engineering.md](./engineering.md) | `ENG` | [`03-knowledge-base/03-engineering/`](../03-knowledge-base/03-engineering/README.md) | 沉淀 Context 工程、ACI 工具接口、容错状态机、沙箱与 Eval 机制 |
| [adr-decision.md](./adr-decision.md) | `ADR` | [`03-knowledge-base/04-decisions/`](../03-knowledge-base/04-decisions/README.md) | 固化关键技术选型、备选方案对比、Trade-off 代价与推翻条件 |
| [best-practice.md](./best-practice.md) | `BP` | [`03-knowledge-base/05-best-practices/`](../03-knowledge-base/05-best-practices/README.md) | 将实战经验提炼为正反模式对照表与可执行自检 Checklist |

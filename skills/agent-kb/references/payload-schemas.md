# JSON Payload Schemas for `kb.py ingest`

Pass a single UTF-8 JSON object via `--input /tmp/agent_kb_draft.json`.

## Common Envelope

```json
{
  "type": "PITFALL",
  "slug": "concise-ascii-kebab-slug",
  "title": "一句话点明现象与核心结论（不含编号前缀）",
  "status": "",
  "domains": ["Context 工程", "ACI 工具设计"],
  "tags": ["tool-calling", "retry-loop"],
  "related": ["J-001", "ADR-001"],
  "sections": {}
}
```

- `slug` (**required**): Lowercase ASCII kebab-case (`[a-z0-9-]+`), used in filename `<ID>-<slug>.md`.
- `id` (*optional*): Omit to auto-allocate the next sequential ID (`SPARK-xxx`, `J-xxx`, `WIN-xxx`, `PIT-xxx`, `DISC-xxx`, `SCEN-xxx`, `ARCH-xxx`, `ENG-xxx`, `ADR-xxx`, `BP-xxx`).
- `related` (*optional*): Existing KB IDs only (verified by Gate 3).

---

## `sections` Keys by `type`

### 1. `WIN` / `PITFALL` / `DISCOVERY` (`02-field-notes/`)
All 4 keys required:
- `what_happened`: 具体现象与触发前置条件（脱敏后的真实特征与定量表现）
- `root_cause`: 直接原因 -> 深层根因 -> 共性场景抽象（哪类场景都会撞上同一规律）
- `solution`: 通用解法 / 行动启示 + 适用边界（什么情况下不适用）
- `verification`: 改动前 vs 改动后可观测指标对比

### 2. `SPARK` (`00-inbox/`)
- `phenomenon`: 触发契机、原始现象与直觉猜想

### 3. `JOURNEY` (`01-journeys/`)
First 5 keys required (`feedback` optional while in progress):
- `spark`: 触发痛点与第一直觉方案（及直觉隐患）
- `scenario`: 真实约束、容错/延迟预算、确定性代码 vs LLM 职责切分
- `architecture`: 控制流拓扑与备选方案对比表（优劣与死穴）
- `engineering`: Context 组织、ACI 工具防呆、熔断兜底与最小评测集设计
- `decision`: 当前拍板方案、未验证假设与推翻信号（Kill Criteria）
- `feedback`: 实战验证结果与沉淀链接

### 4. `ADR` (`03-knowledge-base/04-decisions/`)
All 5 keys required:
- `context`: 业务/技术背景与核心张力（哪两个诉求冲突）
- `options`: 备选方案评估及各自采纳/放弃理由
- `decision`: 明确架构或工程规定
- `consequences`: 正面收益与主动承担的代价
- `revisit`: 重审与推翻条件（未来什么前提变化时应推翻本决策）

### 5. `BP` (`03-knowledge-base/05-best-practices/`)
All 5 keys required:
- `principle`: 一句话高密度核心主张（建议引用块 `> **...**`）
- `why`: 违反该原则时的典型系统故障症状
- `dos_donts`: Markdown 表格对比 `❌ 反模式` vs `✅ 最佳实践`
- `checklist`: `- [ ]` 可执行自检清单
- `boundaries`: 适用条件与无需过度设计的例外情况

### 6. `SCENARIO` / `ARCH` / `ENG` (`03-knowledge-base/01..03/`)
- `SCENARIO`: `characteristics` (required), `boundaries` (required), `metrics` (optional)
- `ARCH`: `topology` (required), `tradeoffs` (required), `evolution` (optional)
- `ENG`: `problem` (required), `mechanism` (required), `verification` (optional)

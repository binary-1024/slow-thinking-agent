# JSON Payload Schemas for `kb.py ingest` & `kb.py update`

## A. `kb.py ingest` Envelope (Create New Card)

Pass UTF-8 JSON via `stdin` (`<<'JSON'`) or `--input <file>`:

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

- `slug` (**required**): Lowercase ASCII kebab-case (`[a-z0-9-]+`), forming `<ID>-<slug>.md`.
- `id` (*optional*): Omit to auto-allocate next sequential ID (`SPARK-xxx`, `J-xxx`, `WIN-xxx`, `PIT-xxx`, `DISC-xxx`, `SCEN-xxx`, `ARCH-xxx`, `ENG-xxx`, `ADR-xxx`, `BP-xxx`).
- `related` (*optional*): Existing KB IDs (`reindex` automatically populates reverse `backlinks` on referenced cards).

### `sections` Keys by `type`

1. **`WIN` / `PITFALL` / `DISCOVERY`** (`02-field-notes/{wins,pitfalls,discoveries}/` — all 4 required):
   - `what_happened`: 具体现象与触发前置条件（脱敏后的真实特征与定量表现）
   - `root_cause`: 直接原因 -> 深层根因 -> 共性场景抽象
   - `solution`: 通用解法 / 行动启示 + 适用边界（什么情况下不适用）
   - `verification`: 改动前 vs 改动后可观测指标对比
2. **`SPARK`** (`00-inbox/`):
   - `phenomenon` (required): 触发契机、原始现象与直觉猜想
3. **`JOURNEY`** (`01-journeys/` — first 5 required, `feedback` optional while `推演中`):
   - `spark`: 触发痛点与第一直觉方案（及直觉隐患）
   - `scenario`: 真实约束、容错/延迟预算、确定性代码 vs LLM 职责切分
   - `architecture`: 控制流拓扑与备选方案对比表（优劣与死穴）
   - `engineering`: Context 组织、ACI 工具防呆、熔断兜底与最小评测集设计
   - `decision`: 当前拍板方案、未验证假设与推翻信号（Kill Criteria）
   - `feedback`: 实战验证结果与沉淀链接（可在实验完成后用 `kb.py update` 回填）
4. **`ADR`** (`03-knowledge-base/04-decisions/` — all 5 required):
   - `context`, `options`, `decision`, `consequences`, `revisit`
5. **`BP`** (`03-knowledge-base/05-best-practices/` — all 5 required):
   - `principle`, `why`, `dos_donts`, `checklist`, `boundaries`
6. **`SCENARIO` / `ARCH` / `ENG`** (`03-knowledge-base/01..03/`):
   - `SCENARIO`: `characteristics` (required), `boundaries` (required), `metrics` (optional)
   - `ARCH`: `topology` (required), `tradeoffs` (required), `evolution` (optional)
   - `ENG`: `problem` (required), `mechanism` (required), `verification` (optional)

---

## B. `kb.py update --id <ID> --stdin` Envelope (Evolve Existing Card)

```json
{
  "status": "已沉淀",
  "add_related": ["PIT-002", "ADR-002"],
  "add_tags": ["verified-in-prod"],
  "sections": {
    "feedback": "补充或替换对应章节的正文内容"
  }
}
```

- Any key in `sections` matching the card type's `section_templates` (e.g. `feedback` on `JOURNEY`, `phenomenon` on `SPARK`) updates that `## ` section in place or appends it cleanly if not yet present.

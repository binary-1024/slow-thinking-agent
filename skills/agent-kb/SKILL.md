---
name: agent-kb
description: >-
  Captures, searches, and distills Agent development insights, pitfalls (踩坑),
  wins (好经验), discoveries (新发现), sparks (闪念), step-by-step design journeys
  (慢思考推演), ADRs (架构工程决策), and best practices into the user's central
  "慢慢思考agent 开发与设计" knowledge base from ANY project workspace. Activate
  whenever the user asks to record a lesson/pitfall/idea/decision into their
  Agent knowledge base, check past Agent pitfalls or ADRs, or supersede an
  outdated Agent design decision.
---

# Slow-Thinking Agent Knowledge Base Curator (`agent-kb`)

Use this skill from **any workspace** to query or contribute desensitized engineering insights into the user's central Git + VitePress Agent Knowledge Base (`$HOME/WorkSpace/慢慢思考agent 开发与设计`).

- **Engine CLI**: [kb.py](../../scripts/kb.py) (`"$HOME/WorkSpace/慢慢思考agent 开发与设计/scripts/kb.py"`)
- **JSON Payload Schemas**: Read [payload-schemas.md](./references/payload-schemas.md) when constructing an `ingest` draft.

---

## Mandatory Security & Privacy Rules (Public GitHub Pages Target!)

The target knowledge base publishes to a **public GitHub Pages website**. Before writing any draft:
1. **Strict Desensitization**: Strip all API keys/tokens, credentials, private URLs/domains, RFC1918 internal IPs, proprietary business/customer identifiers, and local OS user home paths (`/Users/<name>/...`). Rewrite concrete repo paths/names into generic architectural roles (e.g. `order-sync-worker`, `<workspace>/config.yml`).
2. **No Point-Fix Raw Logs**: Never dump raw stack traces alone. Always abstract: `具体现象 -> 触发场景约束 -> 深层根因与共性抽象 -> 通用解法 -> 验证对比 / 失效边界`.
3. **Two-Stage Public Sync (Default)**: Always ingest with `--commit` ONLY (no `--push`), show the user the desensitized summary + assigned ID, and push (`sync`) **only after explicit user confirmation**.

---

## Cross-Project Workflow (4 Steps)

### Step 1: Search Existing Knowledge First (Recall & Conflict Check)

Before adding a new note (or when answering a past-experience query), search the KB:
```bash
python3 "$HOME/WorkSpace/慢慢思考agent 开发与设计/scripts/kb.py" search "<space-separated keywords>" --json
```
*(Note: When running from a different workspace, attempt in standard sandbox first; if blocked by cross-workspace `EPERM`, re-run ONLY the `kb.py` command with `BypassSandbox: true`.)*

- **Resonance**: Pass related entry IDs (`["J-001", "ADR-001", ...]`) into the new card's `related` array so bidirectional links are generated automatically.
- **Decision Falsification**: If real-world evidence in the current project disproves an existing `ADR-xxx`, inform the user and offer to ingest a new `ADR-yyy` + run `kb.py supersede --id ADR-xxx --by ADR-yyy --reason "..."` (never delete superseded history).

### Step 2: Frame & Clarify (Low Friction)

Choose the target `type`:
- `SPARK`: Quick raw question, hunch, or unverified idea (`00-inbox/`)
- `WIN` / `PITFALL` / `DISCOVERY`: Concrete validated win, bug/pitfall postmortem, or model behavior discovery (`02-field-notes/`)
- `JOURNEY`: Full 6-step slow-thinking reasoning from spark/requirement to architecture & engineering decision (`01-journeys/`)
- `SCENARIO` / `ARCH` / `ENG` / `ADR` / `BP`: Distilled domain guide, architecture/engineering decision record, or actionable checklist (`03-knowledge-base/`)

If critical context (such as the counterfactual failure boundary) cannot be inferred from the active conversation, ask **at most 1 concise question**; otherwise proceed directly without interrupting the user's main project flow.

### Step 3: Draft in `/tmp` & Run Atomic Local Ingest (`--commit`)

1. Read [payload-schemas.md](./references/payload-schemas.md) and write the desensitized JSON payload to `/tmp/agent_kb_draft.json` (runs inside sandbox).
2. Execute atomic ingestion + 4-layer verification + local Git commit:
   ```bash
   python3 "$HOME/WorkSpace/慢慢思考agent 开发与设计/scripts/kb.py" ingest --input /tmp/agent_kb_draft.json --commit
   ```
   `kb.py` automatically allocates the next sequential ID, checks for leaked secrets/IPs/paths, writes the Markdown file, refreshes `README.md` / `STATUS.md` / `.vitepress/kb-index.json`, runs `verify`, and creates a semantic commit (`pitfall(PIT-xxx): ...`). If any check fails, `kb.py` rolls back cleanly—fix the draft and retry.

### Step 4: Present Desensitized Preview & Confirm Before `sync`

Report the assigned `ID`, `path`, desensitized core takeaway, and commit hash, then ask in one sentence whether to publish to GitHub Pages now. Only when confirmed by the user, run:
```bash
python3 "$HOME/WorkSpace/慢慢思考agent 开发与设计/scripts/kb.py" sync
```

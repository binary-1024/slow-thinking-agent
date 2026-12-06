---
name: agent-kb
description: >-
  Captures, searches, updates, and distills Agent development insights, pitfalls
  (踩坑), wins (好经验), discoveries (新发现), sparks (闪念), step-by-step design
  journeys (慢思考推演), ADRs (架构工程决策), and best practices into the user's
  central Slow-Thinking Agent Knowledge Base from ANY project workspace.
  Activate whenever the user asks to record a lesson/pitfall/idea/decision into
  their Agent knowledge base, evolve or close out a Journey/Spark, check past
  Agent pitfalls or ADRs, or supersede an outdated Agent design decision.
---

# Slow-Thinking Agent Knowledge Base Curator (`agent-kb`)

Use this skill from **any workspace** to query, add, or evolve desensitized engineering insights in the user's central Git + VitePress Agent Knowledge Base.

- **Portable Engine CLI Path**: Derive `<KB_ROOT>` from this `SKILL.md`'s own path (`<SKILL_DIR>/../../scripts/kb.py`), or invoke via the global symlink `"$HOME/.agents/skills/agent-kb/../../scripts/kb.py"` (also linked at [kb.py](../../scripts/kb.py)).
- **JSON Payload Schemas**: Read [payload-schemas.md](./references/payload-schemas.md) before calling `ingest` or `update`.
- **Low-Noise Global Rule**: Installed via `kb.py install-skill` from [global-nudge-rule.md](./references/global-nudge-rule.md); trigger history & snapshots are stored safely on `/Volumes/ds_harness/agent-kb/` (inspect via `kb.py stats`).

---

## Mandatory Security & Privacy Rules (Public GitHub Pages Target!)

The target knowledge base publishes to a **public GitHub Pages website**. Before running `ingest`, `update`, or `supersede`:
1. **Strict Desensitization**: Strip all API keys/tokens, credentials, JWTs, DB connection URIs, IM webhooks, private domains, RFC1918 internal IPs, proprietary customer/repo names, and local OS user home paths (`/Users/<name>/...`). Generalize concrete project paths into architectural roles (e.g. `vuln-sync-worker`, `<workspace>/config.yml`).
2. **No Point-Fix Raw Logs**: Never dump raw stack traces alone. Always abstract: `具体现象 -> 触发场景约束 -> 深层根因与共性抽象 -> 通用解法 -> 验证对比 / 失效边界`.
3. **Two-Stage Public Sync (Default)**: Run mutations with `--commit` ONLY (never `--push` unprompted), show the user the desensitized summary + assigned ID + commit hash, and run `sync` **only after explicit user confirmation**.

---

## Cross-Project Workflows

### 1. Search Existing Knowledge First (Recall & Conflict Check)

Supports both English keywords and natural Chinese phrases (CJK bigram hybrid search):
```bash
python3 "$HOME/.agents/skills/agent-kb/../../scripts/kb.py" search "上下文稀释 工具重试" --json
```
*(When invoked from another workspace, try standard sandbox first; if blocked by cross-workspace `EPERM`, re-run ONLY the `kb.py` command with `BypassSandbox: true`.)*

- **Bidirectional Graph**: Pass related entry IDs (`["J-001", "ADR-001"]`) in `related`; `kb.py reindex` automatically computes reverse `backlinks` across `.vitepress/kb-index.json` and directory `README.md` tables.

### 2. Create a New Card (`ingest --commit` via `stdin`)

1. Choose `type` (`SPARK`, `JOURNEY`, `WIN`, `PITFALL`, `DISCOVERY`, `SCENARIO`, `ARCH`, `ENG`, `ADR`, `BP`) and read [payload-schemas.md](./references/payload-schemas.md). Ask **at most 1 concise question** only if a critical counterfactual boundary cannot be inferred from context.
2. Pipe the desensitized JSON payload directly via heredoc (`stdin` avoids `/tmp` race conditions) with `--commit`:
   ```bash
   python3 "$HOME/.agents/skills/agent-kb/../../scripts/kb.py" ingest --commit <<'JSON'
   {
     "type": "PITFALL",
     "slug": "concise-ascii-slug",
     "title": "一句话点明现象与核心结论",
     "domains": ["Context 工程"],
     "tags": ["tool-calling"],
     "related": ["J-001"],
     "sections": {
       "what_happened": "...",
       "root_cause": "...",
       "solution": "...",
       "verification": "..."
     }
   }
   JSON
   ```
   `kb.py` allocates the next ID, checks sensitive leaks, writes Markdown, refreshes all indexes, verifies all 4 gates, and creates an isolated Git commit (`git commit --only`).

### 3. Evolve / Close Out an Existing Spark or Journey (`update --commit`)

When promoting a `SPARK-xxx` to a `JOURNEY`, or returning to a `推演中` `J-xxx` after real-world validation to fill in `Step 6：实战反馈与沉淀归档`:
```bash
python3 "$HOME/.agents/skills/agent-kb/../../scripts/kb.py" update --id J-002 --commit --stdin <<'JSON'
{
  "status": "已沉淀",
  "add_related": ["PIT-003", "ADR-003"],
  "sections": {
    "feedback": "- **正面验证**：...\n- **打脸与踩坑**：详见 PIT-003..."
  }
}
JSON
```

### 4. Supersede a Falsified Decision (`supersede --commit`)

Never delete disproven ADRs. After ingesting the replacement `ADR-yyy` (`--commit`), mark `ADR-xxx` superseded in-place with `--commit`:
```bash
python3 "$HOME/.agents/skills/agent-kb/../../scripts/kb.py" supersede --id ADR-001 --by ADR-003 --reason "新场景下前提 X 失效" --commit
```

### 5. Preview & Confirm Before Publishing (`sync`)

Present the committed `ID`, `path`, commit hash, and desensitized summary to the user, then ask whether to publish to GitHub Pages. Only after confirmation, run:
```bash
python3 "$HOME/.agents/skills/agent-kb/../../scripts/kb.py" sync
```

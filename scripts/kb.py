#!/usr/bin/env python3
"""Zero-dependency CLI engine and security guardrail suite for Slow-Thinking Agent KB.

Capabilities:
  - search:        Fast cross-project search across IDs, titles, tags, domains, and content.
  - next-id:       Compute next sequential ID for a card type.
  - ingest:        Validate, desensitize-check, allocate ID, render Markdown, reindex, verify,
                   and optionally commit/push a new knowledge card atomically (fail-closed).
  - supersede:     Mark an existing ADR/Journey as Superseded in-place without deleting history.
  - reindex:       Regenerate .vitepress/kb-index.json and auto-index blocks in README/STATUS.
  - verify:        Run 4 deterministic gates:
                     1) GitHub Actions supply-chain security (40-char SHA, least privilege, etc.)
                     2) Public-repo secret, PII, private IP, and local host-path leak scan
                     3) Frontmatter schema, ID uniqueness, cross-reference, & section completeness
                     4) Markdown relative link resolution & VitePress Vue-parser safety
  - sync:          Verify + commit (if needed) + push main upstream.
  - install-hooks: Install local Git pre-commit hook enforcing `kb.py verify`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import stat
import subprocess
import sys
from dataclasses import dataclass
from typing import Any

DEFAULT_ROOT = pathlib.Path(__file__).resolve().parent.parent

AUTO_INDEX_START = "<!-- KB-AUTO-INDEX:START -->"
AUTO_INDEX_END = "<!-- KB-AUTO-INDEX:END -->"


@dataclass(frozen=True)
class CardSpec:
    type_name: str
    prefix: str
    rel_dir: str
    commit_type: str
    default_status: str
    required_sections: tuple[str, ...]
    section_templates: tuple[tuple[str, str], ...]


CARD_SPECS: dict[str, CardSpec] = {
    "SPARK": CardSpec(
        type_name="SPARK",
        prefix="SPARK",
        rel_dir="00-inbox",
        commit_type="spark",
        default_status="Open",
        required_sections=("原始现象与直觉疑问",),
        section_templates=(("phenomenon", "原始现象与直觉疑问"),),
    ),
    "JOURNEY": CardSpec(
        type_name="JOURNEY",
        prefix="J",
        rel_dir="01-journeys",
        commit_type="journey",
        default_status="推演中",
        required_sections=(
            "源起念头",
            "场景定界",
            "架构推演",
            "工程化落地",
            "拍板决策",
        ),
        section_templates=(
            ("spark", "Step 1：源起念头与第一直觉（Spark & First Intuition）"),
            ("scenario", "Step 2：场景定界与边界拷问（Scenario Framing）"),
            ("architecture", "Step 3：架构推演与方案对比（Architecture Options）"),
            ("engineering", "Step 4：工程化落地拆解（Engineering Design）"),
            ("decision", "Step 5：拍板决策与可证伪假设（Decision & Falsifiable Hypotheses）"),
            ("feedback", "Step 6：实战反馈与沉淀归档（Field Feedback & Distillation）"),
        ),
    ),
    "WIN": CardSpec(
        type_name="WIN",
        prefix="WIN",
        rel_dir="02-field-notes/wins",
        commit_type="win",
        default_status="Verified",
        required_sections=("现场还原", "根因剖析与共性场景抽象", "通用解法", "验证对比"),
        section_templates=(
            ("what_happened", "1. 现场还原（What Happened）"),
            ("root_cause", "2. 根因剖析与共性场景抽象（Root Cause & Abstraction）"),
            ("solution", "3. 通用解法 / 行动启示（Generalizable Solution）"),
            ("verification", "4. 验证对比（Before vs After）"),
        ),
    ),
    "PITFALL": CardSpec(
        type_name="PITFALL",
        prefix="PIT",
        rel_dir="02-field-notes/pitfalls",
        commit_type="pitfall",
        default_status="Verified",
        required_sections=("现场还原", "根因剖析与共性场景抽象", "通用解法", "验证对比"),
        section_templates=(
            ("what_happened", "1. 现场还原（What Happened）"),
            ("root_cause", "2. 根因剖析与共性场景抽象（Root Cause & Abstraction）"),
            ("solution", "3. 通用解法 / 行动启示（Generalizable Solution）"),
            ("verification", "4. 验证对比（Before vs After）"),
        ),
    ),
    "DISCOVERY": CardSpec(
        type_name="DISCOVERY",
        prefix="DISC",
        rel_dir="02-field-notes/discoveries",
        commit_type="discovery",
        default_status="Observed",
        required_sections=("现场还原", "根因剖析与共性场景抽象", "通用解法", "验证对比"),
        section_templates=(
            ("what_happened", "1. 现场还原（What Happened）"),
            ("root_cause", "2. 根因剖析与共性场景抽象（Root Cause & Abstraction）"),
            ("solution", "3. 通用解法 / 行动启示（Generalizable Solution）"),
            ("verification", "4. 验证对比（Before vs After）"),
        ),
    ),
    "SCENARIO": CardSpec(
        type_name="SCENARIO",
        prefix="SCEN",
        rel_dir="03-knowledge-base/01-scenarios",
        commit_type="distill",
        default_status="Published",
        required_sections=("场景特征与核心约束", "Agent 适用边界与切分"),
        section_templates=(
            ("characteristics", "1. 场景特征与核心约束"),
            ("boundaries", "2. Agent 适用边界与切分"),
            ("metrics", "3. 验收指标与典型陷阱"),
        ),
    ),
    "ARCH": CardSpec(
        type_name="ARCH",
        prefix="ARCH",
        rel_dir="03-knowledge-base/02-architecture",
        commit_type="distill",
        default_status="Published",
        required_sections=("核心认知与控制流拓扑", "权衡代价与适用边界"),
        section_templates=(
            ("topology", "1. 核心认知与控制流拓扑"),
            ("tradeoffs", "2. 权衡代价与适用边界"),
            ("evolution", "3. 演进触发信号"),
        ),
    ),
    "ENG": CardSpec(
        type_name="ENG",
        prefix="ENG",
        rel_dir="03-knowledge-base/03-engineering",
        commit_type="distill",
        default_status="Published",
        required_sections=("工程痛点与失效模式", "核心实现机制"),
        section_templates=(
            ("problem", "1. 工程痛点与失效模式"),
            ("mechanism", "2. 核心实现机制"),
            ("verification", "3. 评测与可观测性指标"),
        ),
    ),
    "ADR": CardSpec(
        type_name="ADR",
        prefix="ADR",
        rel_dir="03-knowledge-base/04-decisions",
        commit_type="decision",
        default_status="Accepted",
        required_sections=(
            "决策背景与核心矛盾",
            "备选方案评估",
            "最终决策内容",
            "后果与代价",
            "重审与推翻条件",
        ),
        section_templates=(
            ("context", "1. 决策背景与核心矛盾（Context & Tension）"),
            ("options", "2. 备选方案评估（Considered Options）"),
            ("decision", "3. 最终决策内容（Decision）"),
            ("consequences", "4. 后果与代价（Consequences & Trade-offs）"),
            ("revisit", "5. 重审与推翻条件（Revisit / Falsification Triggers）"),
        ),
    ),
    "BP": CardSpec(
        type_name="BP",
        prefix="BP",
        rel_dir="03-knowledge-base/05-best-practices",
        commit_type="distill",
        default_status="实战反复验证",
        required_sections=(
            "核心原则",
            "为什么要这么做",
            "正反模式对照",
            "落地自检清单",
            "适用边界与例外",
        ),
        section_templates=(
            ("principle", "1. 核心原则（一句话记住）"),
            ("why", "2. 为什么要这么做？（Why It Matters）"),
            ("dos_donts", "3. 正反模式对照（Do's vs Don'ts）"),
            ("checklist", "4. 落地自检清单（Actionable Checklist）"),
            ("boundaries", "5. 适用边界与例外（Boundaries & Exceptions）"),
        ),
    ),
}

DIR_TO_SPEC: dict[str, CardSpec] = {spec.rel_dir: spec for spec in CARD_SPECS.values()}
PREFIX_TO_SPEC: dict[str, CardSpec] = {spec.prefix: spec for spec in CARD_SPECS.values()}

SENSITIVE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "GitHub Token",
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    ),
    (
        "API Secret Key",
        re.compile(
            r"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[A-Za-z0-9-]{10,})\b"
        ),
    ),
    (
        "PEM Private Key",
        re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"),
    ),
    (
        "URL Basic-Auth Credential",
        re.compile(r"https?://[^/\s:@]+:[^/\s:@]+@[^\s]+"),
    ),
    (
        "Private RFC1918 IPv4",
        re.compile(
            r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b"
        ),
    ),
    (
        "Local OS User Home Path",
        re.compile(
            r"(?:/Users/[A-Za-z0-9._-]+/|/home/(?!runner\b)[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+\\)"
        ),
    ),
)

SKIP_SCAN_DIRS = {".git", "node_modules", "dist", "cache", "__pycache__"}


# ---------------------------------------------------------------------------
# Minimal Stdlib Frontmatter Parser & Serializer
# ---------------------------------------------------------------------------


def _unquote_yaml_scalar(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        if val[0] == '"':
            try:
                return json.loads(val)
            except json.JSONDecodeError:
                return val[1:-1]
        return val[1:-1]
    return val


def parse_frontmatter(md_text: str) -> tuple[dict[str, Any] | None, str]:
    """Parse standard YAML frontmatter using Python stdlib only."""
    if not md_text.startswith("---\n"):
        return None, md_text
    end_idx = md_text.find("\n---\n", 4)
    if end_idx == -1:
        return None, md_text

    fm_block = md_text[4:end_idx]
    body = md_text[end_idx + 5 :]
    meta: dict[str, Any] = {}
    current_list_key: str | None = None

    for raw_line in fm_block.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_list_key is not None:
            meta[current_list_key].append(_unquote_yaml_scalar(stripped[2:]))
            continue

        current_list_key = None
        if ":" not in raw_line:
            return None, md_text
        key, raw_val = raw_line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()
        if not val:
            meta[key] = []
            current_list_key = key
        elif val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            if not inner:
                meta[key] = []
            else:
                try:
                    parsed = json.loads(val)
                    meta[key] = [str(x) for x in parsed]
                except json.JSONDecodeError:
                    meta[key] = [_unquote_yaml_scalar(p) for p in inner.split(",") if p.strip()]
        else:
            meta[key] = _unquote_yaml_scalar(val)

    return meta, body


def dump_frontmatter(meta: dict[str, Any]) -> str:
    """Serialize frontmatter deterministically using JSON-compatible YAML."""
    ordered_keys = [
        "id",
        "type",
        "title",
        "date",
        "status",
        "domains",
        "tags",
        "related",
        "superseded_by",
    ]
    lines = ["---"]
    for key in ordered_keys:
        if key not in meta:
            continue
        val = meta[key]
        if val in (None, "") and key == "superseded_by":
            continue
        if isinstance(val, list):
            items_json = ", ".join(json.dumps(str(x), ensure_ascii=False) for x in val)
            lines.append(f"{key}: [{items_json}]")
        else:
            lines.append(f"{key}: {json.dumps(str(val), ensure_ascii=False)}")
    lines.append("---")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Entry Discovery & Helpers
# ---------------------------------------------------------------------------


def slugify_ascii(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")
    if not slug or len(slug) < 2:
        raise ValueError(
            f"Invalid slug '{raw}': provide a concise ASCII hyphenated slug (e.g. 'tool-timeout-retry')."
        )
    return slug[:64].rstrip("-")


def load_all_entries(root: pathlib.Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for rel_dir, spec in DIR_TO_SPEC.items():
        abs_dir = root / rel_dir
        if not abs_dir.exists():
            continue
        for md_path in sorted(abs_dir.glob("*.md")):
            if md_path.name == "README.md":
                continue
            text = md_path.read_text(encoding="utf-8")
            meta, body = parse_frontmatter(text)
            rel_posix = md_path.relative_to(root).as_posix()
            entries.append(
                {
                    "path": rel_posix,
                    "abs_path": md_path,
                    "dir_spec": spec,
                    "meta": meta,
                    "body": body,
                }
            )
    return entries


def compute_next_id(root: pathlib.Path, card_type: str) -> str:
    upper = card_type.upper()
    if upper not in CARD_SPECS:
        raise ValueError(f"Unknown card type '{card_type}'. Valid: {', '.join(CARD_SPECS)}")
    spec = CARD_SPECS[upper]
    id_re = re.compile(rf"^{re.escape(spec.prefix)}-(\d+)$")
    max_num = 0
    for item in load_all_entries(root):
        meta = item["meta"] or {}
        cid = str(meta.get("id", ""))
        m = id_re.match(cid)
        if m:
            max_num = max(max_num, int(m.group(1)))
        fname_m = re.match(rf"^{re.escape(spec.prefix)}-(\d+)-", item["abs_path"].name)
        if fname_m:
            max_num = max(max_num, int(fname_m.group(1)))
    return f"{spec.prefix}-{max_num + 1:03d}"


def relative_md_link(from_dir: pathlib.Path, to_file: pathlib.Path) -> str:
    rel = os.path.relpath(to_file, start=from_dir).replace(os.sep, "/")
    if not rel.startswith("."):
        rel = f"./{rel}"
    return rel


# ---------------------------------------------------------------------------
# Gate 1: GitHub Actions Supply-Chain Security Gate
# ---------------------------------------------------------------------------

SHA40_USES_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}$")


def check_github_workflows(root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    wf_dir = root / ".github" / "workflows"
    if not wf_dir.exists():
        return errors

    wf_files = sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml")))
    for wf in wf_files:
        rel = wf.relative_to(root).as_posix()
        lines = wf.read_text(encoding="utf-8").splitlines()

        has_top_deny_permissions = False
        in_jobs = False
        current_job: str | None = None
        job_timeouts: dict[str, bool] = {}

        in_run_block = False
        run_indent = 0

        checkout_step_active = False
        checkout_has_persist_false = False
        checkout_line = 0

        for idx, raw_line in enumerate(lines, 1):
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(raw_line) - len(raw_line.lstrip(" "))

            # Close multi-line run block when indentation drops back
            if in_run_block:
                if indent <= run_indent:
                    in_run_block = False
                else:
                    if "${{" in raw_line:
                        errors.append(
                            f"[{rel}:{idx}] Security: Untrusted '${{{{ ... }}}}' interpolation inside `run:` shell block is forbidden."
                        )
                    if re.search(r"\bnpm\s+install\b", stripped):
                        errors.append(
                            f"[{rel}:{idx}] Security: Use `npm ci --ignore-scripts` instead of `npm install` in CI workflows."
                        )
                    continue

            # Flush checkout step check when moving to a new step or top/job block
            if checkout_step_active and (
                (stripped.startswith("- ") and indent <= 6) or indent <= 4
            ):
                if not checkout_has_persist_false:
                    errors.append(
                        f"[{rel}:{checkout_line}] Security: `actions/checkout` must set `persist-credentials: false`."
                    )
                checkout_step_active = False

            if indent == 0:
                if re.match(r"^permissions:\s*\{\s*\}\s*(?:#.*)?$", stripped):
                    has_top_deny_permissions = True
                in_jobs = stripped.startswith("jobs:")
                current_job = None
                continue

            if in_jobs and indent == 2 and stripped.endswith(":") and not stripped.startswith("-"):
                current_job = stripped[:-1].strip()
                job_timeouts[current_job] = False
                continue

            if in_jobs and current_job and indent == 4 and stripped.startswith("timeout-minutes:"):
                val = stripped.split(":", 1)[1].split("#", 1)[0].strip()
                if val.isdigit() and int(val) > 0:
                    job_timeouts[current_job] = True

            # Check `uses:`
            uses_m = re.match(r"^(?:-\s+)?uses:\s*(.+)$", stripped)
            if uses_m:
                raw_target = uses_m.group(1).split("#", 1)[0].strip().strip("'\"")
                if not raw_target.startswith("./"):
                    if not SHA40_USES_RE.match(raw_target):
                        errors.append(
                            f"[{rel}:{idx}] Security: Action `{raw_target}` MUST be pinned to a full 40-char lowercase commit SHA."
                        )
                if raw_target.startswith("actions/checkout@"):
                    checkout_step_active = True
                    checkout_has_persist_false = False
                    checkout_line = idx

            if checkout_step_active and re.match(
                r"^persist-credentials:\s*false\s*(?:#.*)?$", stripped
            ):
                checkout_has_persist_false = True

            # Check `run:`
            run_m = re.match(r"^(?:-\s+)?run:\s*(.*)$", stripped)
            if run_m:
                rhs = run_m.group(1).strip()
                if rhs in ("|", ">", "|-", ">-", "|+", ">+"):
                    in_run_block = True
                    run_indent = indent
                else:
                    if "${{" in rhs:
                        errors.append(
                            f"[{rel}:{idx}] Security: Untrusted '${{{{ ... }}}}' interpolation inside inline `run:` is forbidden."
                        )
                    if re.search(r"\bnpm\s+install\b", rhs):
                        errors.append(
                            f"[{rel}:{idx}] Security: Use `npm ci --ignore-scripts` instead of `npm install` in CI workflows."
                        )

        if checkout_step_active and not checkout_has_persist_false:
            errors.append(
                f"[{rel}:{checkout_line}] Security: `actions/checkout` must set `persist-credentials: false`."
            )

        if not has_top_deny_permissions:
            errors.append(
                f"[{rel}] Security: Workflow must declare top-level `permissions: {{}}` (default deny-all)."
            )

        for job_name, has_timeout in job_timeouts.items():
            if not has_timeout:
                errors.append(
                    f"[{rel}] Security: Job `{job_name}` must explicitly set `timeout-minutes`."
                )

    return errors


# ---------------------------------------------------------------------------
# Gate 2: Public-Repo Secret, PII & Host-Path Leak Gate
# ---------------------------------------------------------------------------


def scan_text_for_leaks(text: str, label: str) -> list[str]:
    findings: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for rule_name, pattern in SENSITIVE_PATTERNS:
            m = pattern.search(line)
            if m:
                sample = m.group(0)
                redacted = sample[:6] + "..." if len(sample) > 9 else "***"
                findings.append(
                    f"[{label}:{lineno}] Sensitive Leak ({rule_name}): matched `{redacted}` — desensitize before writing to public KB."
                )
    return findings


def check_sensitive_leaks(root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_SCAN_DIRS for part in rel_parts):
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".woff", ".woff2"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        errors.extend(scan_text_for_leaks(text, path.relative_to(root).as_posix()))
    return errors


# ---------------------------------------------------------------------------
# Gate 3: Knowledge Base Schema & Slow-Thinking Completeness Gate
# ---------------------------------------------------------------------------


def check_kb_entries(root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    entries = load_all_entries(root)
    seen_ids: dict[str, str] = {}

    for item in entries:
        rel = item["path"]
        meta = item["meta"]
        spec: CardSpec = item["dir_spec"]
        if meta is None:
            errors.append(f"[{rel}] Schema: Missing YAML frontmatter block (`--- ... ---`).")
            continue

        for req_field in ("id", "type", "title", "date", "status", "domains", "tags", "related"):
            if req_field not in meta:
                errors.append(f"[{rel}] Schema: Missing required frontmatter field `{req_field}`.")

        cid = str(meta.get("id", "")).strip()
        ctype = str(meta.get("type", "")).strip()
        if ctype != spec.type_name:
            errors.append(
                f"[{rel}] Schema: Frontmatter `type: {ctype}` does not match directory `{spec.rel_dir}` (expected `{spec.type_name}`)."
            )
        if not re.match(rf"^{re.escape(spec.prefix)}-\d{{3,}}$", cid):
            errors.append(
                f"[{rel}] Schema: Invalid `id: {cid}` (expected `{spec.prefix}-NNN`)."
            )
        if not item["abs_path"].name.startswith(f"{cid}-"):
            errors.append(
                f"[{rel}] Schema: Filename `{item['abs_path'].name}` must start with `{cid}-`."
            )
        if cid in seen_ids:
            errors.append(f"[{rel}] Schema: Duplicate ID `{cid}` (already used in `{seen_ids[cid]}`).")
        elif cid:
            seen_ids[cid] = rel

        # Check required slow-thinking sections
        headings = [
            m.group(1).strip()
            for m in re.finditer(r"^##\s+(.+)$", item["body"], flags=re.MULTILINE)
        ]
        for req_sec in spec.required_sections:
            if not any(req_sec in h for h in headings):
                errors.append(
                    f"[{rel}] Slow-Thinking Gate: Missing required section heading containing `{req_sec}`."
                )

    # Cross-reference validation (`related` and `superseded_by`)
    for item in entries:
        meta = item["meta"]
        if not meta:
            continue
        rel = item["path"]
        for ref_id in meta.get("related", []):
            if ref_id not in seen_ids:
                errors.append(
                    f"[{rel}] Reference: `related` points to non-existent ID `{ref_id}`."
                )
        sup_by = str(meta.get("superseded_by", "")).strip()
        if sup_by and sup_by not in seen_ids:
            errors.append(
                f"[{rel}] Reference: `superseded_by` points to non-existent ID `{sup_by}`."
            )

    return errors


# ---------------------------------------------------------------------------
# Gate 4: Markdown Relative Links & VitePress Vue-Template Safety Gate
# ---------------------------------------------------------------------------

MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
RAW_NON_ASCII_TAG_RE = re.compile(r"<[^\x00-\x7F][^>]*>")


def check_markdown_and_links(root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    for md in sorted(root.rglob("*.md")):
        rel_parts = md.relative_to(root).parts
        if any(part in SKIP_SCAN_DIRS or part == ".vitepress" for part in rel_parts):
            continue
        rel = md.relative_to(root).as_posix()
        is_vitepress_page = rel_parts[0] not in {"skills", "scripts", "tests"} and rel != "AGENTS.md"
        text = md.read_text(encoding="utf-8")
        _, body = parse_frontmatter(text)

        in_fence = False
        for lineno, line in enumerate(body.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            no_code = re.sub(r"`[^`]*`", "", line)
            for m in MD_LINK_RE.finditer(no_code):
                target = m.group(1).split("#", 1)[0].strip()
                if not target or target.startswith(("http://", "https://", "mailto:")):
                    continue
                resolved = (md.parent / target).resolve()
                if not resolved.exists():
                    errors.append(f"[{rel}:{lineno}] Broken Link: `{target}` does not exist.")
            if is_vitepress_page and RAW_NON_ASCII_TAG_RE.search(no_code):
                errors.append(
                    f"[{rel}:{lineno}] VitePress Safety: Unescaped `<非ASCII...>` breaks Vue compiler; use `【...】` or backticks."
                )
            if is_vitepress_page and "{{" in no_code:
                errors.append(
                    f"[{rel}:{lineno}] VitePress Safety: Bare `{{{{ ... }}}}` outside backticks is parsed by Vue; wrap template expressions in backticks."
                )
    return errors


def verify_repo(root: pathlib.Path) -> tuple[bool, list[str]]:
    all_errors: list[str] = []
    all_errors.extend(check_github_workflows(root))
    all_errors.extend(check_sensitive_leaks(root))
    all_errors.extend(check_kb_entries(root))
    all_errors.extend(check_markdown_and_links(root))
    return (len(all_errors) == 0), all_errors


# ---------------------------------------------------------------------------
# Deterministic Auto-Indexing (`kb-index.json`, `README.md`, `STATUS.md`)
# ---------------------------------------------------------------------------


def replace_auto_block(file_path: pathlib.Path, rendered_inner: str) -> None:
    if not file_path.exists():
        return
    content = file_path.read_text(encoding="utf-8")
    if AUTO_INDEX_START not in content or AUTO_INDEX_END not in content:
        return
    pattern = re.compile(
        rf"{re.escape(AUTO_INDEX_START)}.*?{re.escape(AUTO_INDEX_END)}",
        flags=re.DOTALL,
    )
    replacement = f"{AUTO_INDEX_START}\n{rendered_inner.strip()}\n{AUTO_INDEX_END}"
    updated = pattern.sub(lambda _: replacement, content, count=1)
    if updated != content:
        file_path.write_text(updated, encoding="utf-8")


def reindex_repo(root: pathlib.Path) -> dict[str, Any]:
    entries = load_all_entries(root)
    by_id: dict[str, dict[str, Any]] = {}
    catalog: list[dict[str, Any]] = []

    for item in entries:
        meta = item["meta"]
        if not meta or "id" not in meta:
            continue
        cid = str(meta["id"])
        record = {
            "id": cid,
            "type": str(meta.get("type", "")),
            "title": str(meta.get("title", "")),
            "date": str(meta.get("date", "")),
            "status": str(meta.get("status", "")),
            "domains": list(meta.get("domains", [])),
            "tags": list(meta.get("tags", [])),
            "related": list(meta.get("related", [])),
            "superseded_by": str(meta.get("superseded_by", "")),
            "path": item["path"],
        }
        by_id[cid] = record
        catalog.append(record)

    catalog.sort(key=lambda r: r["id"])
    vp_dir = root / ".vitepress"
    vp_dir.mkdir(parents=True, exist_ok=True)
    index_payload = {
        "schema_version": 1,
        "total_entries": len(catalog),
        "entries": catalog,
    }
    (vp_dir / "kb-index.json").write_text(
        json.dumps(index_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Update per-directory README.md auto-index blocks
    for rel_dir, spec in DIR_TO_SPEC.items():
        readme_path = root / rel_dir / "README.md"
        dir_entries = [e for e in catalog if e["type"] == spec.type_name]
        if not dir_entries:
            inner = f"- *（暂无 `{spec.prefix}-xxx` 条目，可通过全局 `agent-kb` Skill 或 `scripts/kb.py ingest` 自动入库）*"
        elif spec.type_name in {"JOURNEY", "ADR"}:
            rows = [
                "| 编号 | 主题 | 状态 | 日期 | 关联条目 |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
            for e in dir_entries:
                fname = pathlib.Path(e["path"]).name
                rel_links = []
                for rid in e["related"]:
                    if rid in by_id:
                        target_link = relative_md_link(
                            readme_path.parent, root / by_id[rid]["path"]
                        )
                        rel_links.append(f"[{rid}]({target_link})")
                rel_cell = " · ".join(rel_links) if rel_links else "-"
                rows.append(
                    f"| [{e['id']}](./{fname}) | {e['title']} | `{e['status']}` | {e['date']} | {rel_cell} |"
                )
            inner = "\n".join(rows)
        else:
            bullets = []
            for e in dir_entries:
                fname = pathlib.Path(e["path"]).name
                domains_str = " / ".join(e["domains"]) if e["domains"] else spec.type_name
                bullets.append(
                    f"- [{e['id']}：{e['title']}](./{fname})（`{e['status']}` · {domains_str} · {e['date']}）"
                )
            inner = "\n".join(bullets)
        replace_auto_block(readme_path, inner)

    # Update root STATUS.md auto-index block
    status_path = root / "STATUS.md"
    counts_by_type = {t: 0 for t in CARD_SPECS}
    for e in catalog:
        counts_by_type[e["type"]] = counts_by_type.get(e["type"], 0) + 1
    summary_line = (
        f"- **当前沉淀总量**：共 **{len(catalog)}** 篇（"
        f"💡 闪念 `{counts_by_type['SPARK']}` · "
        f"🧭 推演 `{counts_by_type['JOURNEY']}` · "
        f"✅ 好经验 `{counts_by_type['WIN']}` · "
        f"🪤 踩坑 `{counts_by_type['PITFALL']}` · "
        f"🔭 新发现 `{counts_by_type['DISCOVERY']}` · "
        f"⚖️ 决策 `{counts_by_type['ADR']}` · "
        f"🏆 最佳实践 `{counts_by_type['BP']}`）"
    )
    recent = sorted(catalog, key=lambda r: (r["date"], r["id"]), reverse=True)[:10]
    recent_rows = [
        summary_line,
        "",
        "| 编号 | 类型 | 标题 | 状态 | 更新日期 |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for e in recent:
        recent_rows.append(
            f"| [{e['id']}](./{e['path']}) | `{e['type']}` | {e['title']} | `{e['status']}` | {e['date']} |"
        )
    replace_auto_block(status_path, "\n".join(recent_rows))
    return index_payload


# ---------------------------------------------------------------------------
# Search, Ingest, Supersede, Git Hooks & Sync
# ---------------------------------------------------------------------------


def search_entries(
    root: pathlib.Path, query: str, card_type: str | None = None, limit: int = 8
) -> list[dict[str, Any]]:
    tokens = [t.lower() for t in re.split(r"\s+", query.strip()) if t]
    results: list[tuple[int, dict[str, Any]]] = []

    for item in load_all_entries(root):
        meta = item["meta"] or {}
        ctype = str(meta.get("type", ""))
        if card_type and ctype != card_type.upper():
            continue

        cid = str(meta.get("id", ""))
        title = str(meta.get("title", ""))
        tags = " ".join(meta.get("tags", []))
        domains = " ".join(meta.get("domains", []))
        body = item["body"]

        hay_title = f"{cid} {title}".lower()
        hay_meta = f"{tags} {domains}".lower()
        hay_body = body.lower()

        score = 0
        if not tokens:
            score = 1
        else:
            for tok in tokens:
                if tok in hay_title:
                    score += 10
                if tok in hay_meta:
                    score += 6
                if tok in hay_body:
                    score += 2

        if score > 0:
            snippet = ""
            for line in body.splitlines():
                s = line.strip()
                if s and not s.startswith(("#", "---", "- **")):
                    snippet = s[:140]
                    break
            results.append(
                (
                    score,
                    {
                        "score": score,
                        "id": cid,
                        "type": ctype,
                        "title": title,
                        "status": str(meta.get("status", "")),
                        "date": str(meta.get("date", "")),
                        "tags": list(meta.get("tags", [])),
                        "related": list(meta.get("related", [])),
                        "path": item["path"],
                        "snippet": snippet,
                    },
                )
            )

    results.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    return [r for _, r in results[:limit]]


def render_entry_markdown(
    root: pathlib.Path,
    spec: CardSpec,
    cid: str,
    meta: dict[str, Any],
    payload: dict[str, Any],
    target_dir: pathlib.Path,
) -> str:
    by_id = {
        str(e["meta"]["id"]): e["path"]
        for e in load_all_entries(root)
        if e["meta"] and "id" in e["meta"]
    }
    related_links = []
    for rid in meta.get("related", []):
        if rid in by_id:
            rel_url = relative_md_link(target_dir, root / by_id[rid])
            related_links.append(f"[{rid}]({rel_url})")
        else:
            related_links.append(rid)

    header_lines = [
        f"# {cid}：{meta['title']}",
        "",
        f"- **日期**：{meta['date']}",
        f"- **类型**：`{spec.type_name}`",
        f"- **状态**：`{meta['status']}`",
    ]
    if meta.get("domains"):
        header_lines.append(f"- **所属领域**：{' · '.join(f'`{d}`' for d in meta['domains'])}")
    if related_links:
        header_lines.append(f"- **关联脉络**：{' · '.join(related_links)}")
    header_lines.extend(["", "---", ""])

    if payload.get("body_markdown"):
        body_md = str(payload["body_markdown"]).strip()
    elif isinstance(payload.get("sections"), dict):
        sections_dict: dict[str, Any] = payload["sections"]
        sec_blocks: list[str] = []
        for sec_key, heading in spec.section_templates:
            val = str(sections_dict.get(sec_key, "")).strip()
            if not val:
                continue
            sec_blocks.append(f"## {heading}\n\n{val}")
        body_md = "\n\n---\n\n".join(sec_blocks)
    else:
        raise ValueError("Payload must provide either `sections` (object) or `body_markdown` (string).")

    return dump_frontmatter(meta) + "\n" + "\n".join(header_lines) + body_md + "\n"


def ingest_entry(
    root: pathlib.Path,
    payload: dict[str, Any],
    dry_run: bool = False,
    commit: bool = False,
    push: bool = False,
) -> dict[str, Any]:
    raw_type = str(payload.get("type", "")).upper().strip()
    if raw_type not in CARD_SPECS:
        raise ValueError(f"Unsupported `type`: '{raw_type}'. Valid: {', '.join(CARD_SPECS)}")
    spec = CARD_SPECS[raw_type]

    title = str(payload.get("title", "")).strip()
    if not title:
        raise ValueError("Field `title` is required and cannot be empty.")

    slug = slugify_ascii(str(payload.get("slug", "")))
    cid = str(payload.get("id") or compute_next_id(root, raw_type)).strip()
    today = str(payload.get("date") or dt.date.today().isoformat()).strip()
    status = str(payload.get("status") or spec.default_status).strip()
    domains = [str(x).strip() for x in payload.get("domains", []) if str(x).strip()]
    tags = [str(x).strip() for x in payload.get("tags", []) if str(x).strip()]
    related = [str(x).strip() for x in payload.get("related", []) if str(x).strip()]

    if not domains:
        domains = [spec.type_name]
    if not tags:
        tags = [slug]

    # Verify `related` IDs exist up front
    existing_ids = {
        str(e["meta"]["id"])
        for e in load_all_entries(root)
        if e["meta"] and "id" in e["meta"]
    }
    if cid in existing_ids:
        raise ValueError(f"ID `{cid}` already exists in knowledge base.")
    missing_refs = [r for r in related if r not in existing_ids]
    if missing_refs:
        raise ValueError(f"`related` references unknown IDs: {missing_refs}")

    target_dir = root / spec.rel_dir
    target_file = target_dir / f"{cid}-{slug}.md"
    rel_path = target_file.relative_to(root).as_posix()

    meta = {
        "id": cid,
        "type": spec.type_name,
        "title": title,
        "date": today,
        "status": status,
        "domains": domains,
        "tags": tags,
        "related": related,
    }
    rendered = render_entry_markdown(root, spec, cid, meta, payload, target_dir)

    # Pre-write in-memory leak & required-section validation
    leaks = scan_text_for_leaks(rendered, rel_path)
    if leaks:
        raise ValueError("Sensitive leak check failed:\n  " + "\n  ".join(leaks))

    _, body_only = parse_frontmatter(rendered)
    headings = [
        m.group(1).strip()
        for m in re.finditer(r"^##\s+(.+)$", body_only, flags=re.MULTILINE)
    ]
    for req_sec in spec.required_sections:
        if not any(req_sec in h for h in headings):
            raise ValueError(
                f"Slow-Thinking Gate: Missing required section `{req_sec}` for card type `{spec.type_name}`."
            )

    if dry_run:
        return {
            "dry_run": True,
            "id": cid,
            "type": spec.type_name,
            "title": title,
            "path": rel_path,
            "preview": rendered,
        }

    # Snapshot touched index files for atomic rollback if post-write verify fails
    touched_files = [
        target_dir / "README.md",
        root / "STATUS.md",
        root / ".vitepress" / "kb-index.json",
    ]
    backups: dict[pathlib.Path, str | None] = {
        p: (p.read_text(encoding="utf-8") if p.exists() else None) for p in touched_files
    }

    target_dir.mkdir(parents=True, exist_ok=True)
    target_file.write_text(rendered, encoding="utf-8")
    try:
        reindex_repo(root)
        ok, errs = verify_repo(root)
        if not ok:
            raise RuntimeError("Repository verification failed:\n  " + "\n  ".join(errs))
    except Exception:
        if target_file.exists():
            target_file.unlink()
        for p, orig in backups.items():
            if orig is None:
                if p.exists():
                    p.unlink()
            else:
                p.write_text(orig, encoding="utf-8")
        raise

    commit_sha = None
    if commit or push:
        commit_msg = f"{spec.commit_type}({cid}): {title}"
        subprocess.run(
            ["git", "add", rel_path, str((target_dir / "README.md").relative_to(root)), "STATUS.md", ".vitepress/kb-index.json"],
            cwd=root,
            check=True,
        )
        subprocess.run(["git", "commit", "-m", commit_msg], cwd=root, check=True)
        commit_sha = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=root, text=True
        ).strip()
        if push:
            subprocess.run(["git", "push", "origin", "main"], cwd=root, check=True)

    return {
        "dry_run": False,
        "id": cid,
        "type": spec.type_name,
        "title": title,
        "path": rel_path,
        "related": related,
        "commit": commit_sha,
        "pushed": push,
    }


def supersede_entry(
    root: pathlib.Path, old_id: str, new_id: str, reason: str
) -> dict[str, Any]:
    entries = {
        str(e["meta"]["id"]): e
        for e in load_all_entries(root)
        if e["meta"] and "id" in e["meta"]
    }
    if old_id not in entries:
        raise ValueError(f"Target entry `{old_id}` not found.")
    if new_id not in entries:
        raise ValueError(f"Replacement entry `{new_id}` must exist before marking `{old_id}` superseded.")

    old_item = entries[old_id]
    new_item = entries[new_id]
    old_path: pathlib.Path = old_item["abs_path"]
    orig_text = old_path.read_text(encoding="utf-8")

    meta = dict(old_item["meta"])
    meta["status"] = f"Superseded by {new_id}"
    meta["superseded_by"] = new_id
    if new_id not in meta.get("related", []):
        meta.setdefault("related", []).append(new_id)

    rel_link = relative_md_link(old_path.parent, new_item["abs_path"])
    today = dt.date.today().isoformat()
    banner = (
        f"\n> **⚠️ 认知演进说明（{today}）**：本结论已被 [{new_id}]({rel_link}) 演进替代。"
        f"当时失效前提 / 修正原因：{reason.strip()}\n"
    )
    body = old_item["body"]
    # Update inline status bullet if present and inject banner after H1/metadata block
    body = re.sub(
        r"^- \*\*状态\*\*：.*$",
        f"- **状态**：`Superseded by {new_id}`",
        body,
        count=1,
        flags=re.MULTILINE,
    )
    if "---" in body:
        first_hr = body.find("---")
        body = body[:first_hr] + banner + "\n" + body[first_hr:]
    else:
        body = banner + "\n" + body

    updated_text = dump_frontmatter(meta) + "\n" + body.lstrip("\n")
    leaks = scan_text_for_leaks(updated_text, old_item["path"])
    if leaks:
        raise ValueError("Sensitive leak check failed:\n  " + "\n  ".join(leaks))

    old_path.write_text(updated_text, encoding="utf-8")
    try:
        reindex_repo(root)
        ok, errs = verify_repo(root)
        if not ok:
            raise RuntimeError("Verification failed:\n  " + "\n  ".join(errs))
    except Exception:
        old_path.write_text(orig_text, encoding="utf-8")
        reindex_repo(root)
        raise

    return {"superseded": old_id, "by": new_id, "path": old_item["path"]}


def install_git_hooks(root: pathlib.Path) -> pathlib.Path:
    hooks_dir = root / ".git" / "hooks"
    if not hooks_dir.exists():
        raise RuntimeError(f"Git hooks directory not found at {hooks_dir}")
    hook_path = hooks_dir / "pre-commit"
    hook_script = (
        "#!/usr/bin/env sh\n"
        "set -eu\n"
        'REPO_ROOT="$(git rev-parse --show-toplevel)"\n'
        'python3 "$REPO_ROOT/scripts/kb.py" --root "$REPO_ROOT" verify\n'
    )
    hook_path.write_text(hook_script, encoding="utf-8")
    hook_path.chmod(hook_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return hook_path


def install_global_skill(root: pathlib.Path) -> dict[str, str]:
    skill_src = (root / "skills" / "agent-kb").resolve()
    if not (skill_src / "SKILL.md").exists():
        raise RuntimeError(f"Skill source missing at {skill_src / 'SKILL.md'}")

    home = pathlib.Path.home()
    # 1. Register in ~/.gemini/config/skills.json (Antigravity Global Configuration)
    gemini_cfg_dir = home / ".gemini" / "config"
    gemini_cfg_dir.mkdir(parents=True, exist_ok=True)
    skills_json_path = gemini_cfg_dir / "skills.json"

    try:
        rel_to_home = "~/" + (root / "skills").resolve().relative_to(home).as_posix()
    except ValueError:
        rel_to_home = str((root / "skills").resolve())

    if skills_json_path.exists():
        cfg = json.loads(skills_json_path.read_text(encoding="utf-8"))
    else:
        cfg = {}
    entries = cfg.setdefault("entries", [])
    existing_paths = {e.get("path") for e in entries if isinstance(e, dict)}
    if rel_to_home not in existing_paths and str((root / "skills").resolve()) not in existing_paths:
        entries.append({"path": rel_to_home})
        skills_json_path.write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    # 2. Symlink in ~/.agents/skills/agent-kb (Ancestor Hierarchical Discovery)
    agents_skills_dir = home / ".agents" / "skills"
    agents_skills_dir.mkdir(parents=True, exist_ok=True)
    symlink_path = agents_skills_dir / "agent-kb"
    if symlink_path.is_symlink() or symlink_path.exists():
        if symlink_path.is_symlink() and symlink_path.resolve() == skill_src:
            pass
        elif symlink_path.is_symlink():
            symlink_path.unlink()
            symlink_path.symlink_to(skill_src)
    else:
        symlink_path.symlink_to(skill_src)

    return {
        "skills_json": str(skills_json_path),
        "registered_entry": rel_to_home,
        "symlink": str(symlink_path),
    }


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Slow-Thinking Agent Knowledge Base Engine")
    p.add_argument("--root", type=pathlib.Path, default=DEFAULT_ROOT, help="Repository root path")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search existing knowledge base entries")
    p_search.add_argument("query", nargs="?", default="", help="Search keywords")
    p_search.add_argument("--type", dest="card_type", help="Filter by card type (e.g. PITFALL, ADR, BP)")
    p_search.add_argument("--limit", type=int, default=8)
    p_search.add_argument("--json", action="store_true", help="Output JSON")

    p_next = sub.add_parser("next-id", help="Print next sequential ID for a card type")
    p_next.add_argument("card_type", help="Card type (SPARK, JOURNEY, WIN, PITFALL, DISCOVERY, ADR, BP, ...)")

    p_ingest = sub.add_parser("ingest", help="Validate, allocate ID, write Markdown, reindex, and verify")
    p_ingest.add_argument("--input", type=pathlib.Path, help="Path to JSON draft payload (omit to read stdin)")
    p_ingest.add_argument("--dry-run", action="store_true", help="Validate and preview without writing")
    p_ingest.add_argument("--commit", action="store_true", help="Create local semantic Git commit after verify")
    p_ingest.add_argument("--push", action="store_true", help="Commit and push to origin/main")

    p_sup = sub.add_parser("supersede", help="Mark an older ADR/Journey as Superseded in-place")
    p_sup.add_argument("--id", required=True, dest="old_id", help="Old entry ID (e.g. ADR-001)")
    p_sup.add_argument("--by", required=True, dest="new_id", help="New entry ID (e.g. ADR-002)")
    p_sup.add_argument("--reason", required=True, help="Why the old assumption/decision was superseded")

    sub.add_parser("reindex", help="Rebuild .vitepress/kb-index.json and README/STATUS auto-index blocks")
    sub.add_parser("verify", help="Run all 4 security, leak, schema, and link gates")

    p_sync = sub.add_parser("sync", help="Verify clean repo and push local commits to origin/main")
    p_sync.add_argument("--remote", default="origin")
    p_sync.add_argument("--branch", default="main")

    sub.add_parser("install-hooks", help="Install local Git pre-commit security & integrity hook")
    sub.add_parser("install-skill", help="Register skills/agent-kb globally across all workspaces")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.root.resolve()

    try:
        if args.cmd == "search":
            hits = search_entries(root, args.query, args.card_type, args.limit)
            if args.json:
                print(json.dumps(hits, ensure_ascii=False, indent=2))
            elif not hits:
                print("No matching entries found.")
            else:
                for h in hits:
                    print(f"[{h['id']}] ({h['type']} | {h['status']}) {h['title']} -> {h['path']}")
                    if h["snippet"]:
                        print(f"    {h['snippet']}")
            return 0

        if args.cmd == "next-id":
            print(compute_next_id(root, args.card_type))
            return 0

        if args.cmd == "ingest":
            raw_json = (
                args.input.read_text(encoding="utf-8")
                if args.input
                else sys.stdin.read()
            )
            payload = json.loads(raw_json)
            result = ingest_entry(
                root,
                payload,
                dry_run=args.dry_run,
                commit=args.commit,
                push=args.push,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "supersede":
            res = supersede_entry(root, args.old_id, args.new_id, args.reason)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "reindex":
            summary = reindex_repo(root)
            print(f"Reindexed {summary['total_entries']} entries -> .vitepress/kb-index.json")
            return 0

        if args.cmd == "verify":
            ok, errs = verify_repo(root)
            if ok:
                entries_count = len(load_all_entries(root))
                print(
                    f"[OK] Verified {entries_count} KB entries, GitHub Actions SHA/permissions security, secret-leak scan, and Markdown links."
                )
                return 0
            print(f"[FAIL] {len(errs)} verification issue(s) found:", file=sys.stderr)
            for err in errs:
                print(f"  - {err}", file=sys.stderr)
            return 1

        if args.cmd == "sync":
            ok, errs = verify_repo(root)
            if not ok:
                print("[FAIL] Cannot sync; verification failed:", file=sys.stderr)
                for err in errs:
                    print(f"  - {err}", file=sys.stderr)
                return 1
            subprocess.run(["git", "push", args.remote, args.branch], cwd=root, check=True)
            print(f"[OK] Pushed verified commits to {args.remote}/{args.branch}.")
            return 0

        if args.cmd == "install-hooks":
            hp = install_git_hooks(root)
            print(f"[OK] Installed pre-commit hook at {hp}")
            return 0

        if args.cmd == "install-skill":
            info = install_global_skill(root)
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0

    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

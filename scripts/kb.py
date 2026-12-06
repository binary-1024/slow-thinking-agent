#!/usr/bin/env python3
"""Zero-dependency CLI engine and four-layer security/integrity suite for Slow-Thinking Agent KB.

Subcommands:
  - search:        Hybrid English + Chinese (CJK bigram) search with matched-line snippets.
  - next-id:       Compute next sequential ID for a card type.
  - ingest:        Validate, desensitize-check, allocate ID, render Markdown, reindex, verify,
                   and optionally commit/push a new knowledge card atomically (fail-closed).
  - update:        Update status, append related IDs, or fill/replace sections (e.g. Journey Step 6
                   or promoting SPARK -> JOURNEY) atomically with optional isolated Git commit.
  - supersede:     Mark an older ADR/Journey as Superseded in-place without deleting history.
  - reindex:       Regenerate .vitepress/kb-index.json (with bidirectional backlinks) and
                   auto-index blocks in README.md / STATUS.md.
  - verify:        Run 4 deterministic gates (+ optional --check-dist built HTML link audit):
                     1) GitHub Actions supply-chain security (40-char SHA, least privilege, etc.)
                     2) Public-repo secret, PII, webhook, DB URI, private IP & host-path leak scan
                     3) Frontmatter schema, ID uniqueness, index freshness & section completeness
                     4) Markdown relative link resolution & VitePress Vue-compiler safety
  - sync:          Verify clean worktree + all gates and push current branch upstream.
  - install-hooks: Install local Git pre-commit hook enforcing `kb.py verify`.
  - install-skill: Register skills/agent-kb globally across all Antigravity workspaces.
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import time
import urllib.parse
from dataclasses import dataclass
from typing import Any

DEFAULT_ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_EXTERNAL_MOUNT = pathlib.Path("/Volumes/ds_harness")
EXTERNAL_KB_DIRNAME = "agent-kb"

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

SENSITIVE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "SCM / Registry Token",
        re.compile(
            r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|glpat-[A-Za-z0-9_-]{20,}|npm_[A-Za-z0-9]{30,}|pypi-[A-Za-z0-9_-]{30,})\b"
        ),
    ),
    (
        "Cloud / LLM / Agent API Secret",
        re.compile(
            r"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|(?:AKIA|ASIA)[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|hf_[A-Za-z0-9]{28,}|gsk_[A-Za-z0-9]{20,}|tvly-[A-Za-z0-9_-]{20,}|lsv2_(?:pt|sk)_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,})\b"
        ),
    ),
    (
        "Private Cryptographic Key",
        re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY(?: BLOCK)?-----"),
    ),
    (
        "JWT / Bearer Token",
        re.compile(
            r"(?:\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b|Authorization:\s*Bearer\s+[A-Za-z0-9._~+/=-]{20,})"
        ),
    ),
    (
        "Service / Database Credential URI",
        re.compile(
            r"(?:https?|postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis(?:s)?|amqp)://[^/\s:@]*:[^/\s:@]+@[^\s\"'`]+"
        ),
    ),
    (
        "IM / Bot Secret Webhook",
        re.compile(
            r"https://(?:hooks\.slack\.com/services/[A-Za-z0-9/_-]+|open\.feishu\.cn/open-apis/bot/v2/hook/[A-Za-z0-9-]+|qyapi\.weixin\.qq\.com/cgi-bin/webhook/send\?key=[A-Za-z0-9-]+|oapi\.dingtalk\.com/robot/send\?access_token=[A-Za-z0-9-]+)"
        ),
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
            r"(?:/Users/[A-Za-z0-9._-]+(?=/|$|\s|[\"'`])|/home/(?!runner\b)[A-Za-z0-9._-]+(?=/|$|\s|[\"'`])|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+)"
        ),
    ),
)

ALLOWED_HTML_TAGS = {
    "a",
    "b",
    "blockquote",
    "br",
    "code",
    "del",
    "details",
    "div",
    "em",
    "hr",
    "i",
    "img",
    "ins",
    "kbd",
    "li",
    "ol",
    "p",
    "pre",
    "s",
    "span",
    "strong",
    "sub",
    "summary",
    "sup",
    "table",
    "tbody",
    "td",
    "th",
    "thead",
    "tr",
    "u",
    "ul",
}


def _is_ignored_rel_path(rel_parts: tuple[str, ...]) -> bool:
    if not rel_parts:
        return False
    if rel_parts[0] in {".git", "node_modules", ".obsidian"}:
        return True
    if "__pycache__" in rel_parts:
        return True
    if len(rel_parts) >= 2 and rel_parts[0] == ".vitepress" and rel_parts[1] in {"dist", "cache"}:
        return True
    return False


# ---------------------------------------------------------------------------
# Stdlib Frontmatter Parser & Serializer (CRLF, Quotes, Block Scalars Safe)
# ---------------------------------------------------------------------------


def _unquote_yaml_scalar(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        if val[0] == '"':
            try:
                return str(json.loads(val))
            except json.JSONDecodeError:
                return val[1:-1]
        return val[1:-1].replace("''", "'")
    return val


def _parse_inline_yaml_list(val: str) -> list[str]:
    inner = val[1:-1].strip()
    if not inner:
        return []
    for parser in (json.loads, ast.literal_eval):
        try:
            parsed = parser(val)
            if isinstance(parsed, (list, tuple)):
                return [str(x) for x in parsed]
        except Exception:
            pass
    # Fallback CSV split respecting simple quotes
    items: list[str] = []
    cur: list[str] = []
    in_quote: str | None = None
    for ch in inner:
        if in_quote:
            cur.append(ch)
            if ch == in_quote:
                in_quote = None
        elif ch in ('"', "'"):
            in_quote = ch
            cur.append(ch)
        elif ch == ",":
            piece = "".join(cur).strip()
            if piece:
                items.append(_unquote_yaml_scalar(piece))
            cur = []
        else:
            cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        items.append(_unquote_yaml_scalar(tail))
    return items


def parse_frontmatter_with_offset(md_text: str) -> tuple[dict[str, Any] | None, str, int]:
    """Return (meta_dict_or_None, body_text, body_start_line_1based)."""
    normalized = md_text.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        return None, normalized, 1
    end_idx = normalized.find("\n---\n", 4)
    if end_idx == -1:
        return None, normalized, 1

    fm_block = normalized[4:end_idx]
    body = normalized[end_idx + 5 :]
    body_start_line = normalized[: end_idx + 5].count("\n") + 1

    meta: dict[str, Any] = {}
    lines = fm_block.splitlines()
    i = 0
    while i < len(lines):
        raw_line = lines[i]
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if indent > 0 or ":" not in raw_line:
            return None, normalized, 1

        key, raw_val = raw_line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()
        i += 1

        if val in ("|", "|-", "|+", ">", ">-", ">+"):
            fold = val.startswith(">")
            block_lines: list[str] = []
            while i < len(lines):
                nxt = lines[i]
                if not nxt.strip():
                    block_lines.append("")
                    i += 1
                    continue
                if len(nxt) - len(nxt.lstrip(" ")) > 0:
                    block_lines.append(nxt.strip() if fold else nxt.lstrip(" "))
                    i += 1
                else:
                    break
            meta[key] = (" ".join(x for x in block_lines if x) if fold else "\n".join(block_lines)).strip()
        elif not val:
            arr: list[str] = []
            while i < len(lines):
                nxt_s = lines[i].strip()
                if not nxt_s or nxt_s.startswith("#"):
                    i += 1
                    continue
                if nxt_s.startswith("- "):
                    arr.append(_unquote_yaml_scalar(nxt_s[2:]))
                    i += 1
                else:
                    break
            meta[key] = arr
        elif val.startswith("[") and val.endswith("]"):
            meta[key] = _parse_inline_yaml_list(val)
        else:
            meta[key] = _unquote_yaml_scalar(val)

    return meta, body, body_start_line


def parse_frontmatter(md_text: str) -> tuple[dict[str, Any] | None, str]:
    meta, body, _ = parse_frontmatter_with_offset(md_text)
    return meta, body


def dump_frontmatter(meta: dict[str, Any]) -> str:
    """Serialize frontmatter deterministically while preserving extra keys."""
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
    extra_keys = [k for k in meta if k not in ordered_keys]
    lines = ["---"]
    for key in ordered_keys + extra_keys:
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
# Entry Discovery, Natural Sorting & Markdown Fence Stripping
# ---------------------------------------------------------------------------


def natural_id_sort_key(cid: str) -> tuple[str, int, str]:
    m = re.match(r"^([A-Z]+)-(\d+)(.*)$", cid)
    if m:
        return (m.group(1), int(m.group(2)), m.group(3))
    return (cid, 0, "")


def escape_md_table_cell(text: str) -> str:
    return text.replace("|", r"\|").replace("\n", " ").strip()


def iter_non_fenced_lines(text: str, start_line: int = 1) -> list[tuple[int, str]]:
    """Yield (physical_lineno, line) for all lines outside ``` / ~~~ code fences."""
    out: list[tuple[int, str]] = []
    fence_char: str | None = None
    fence_len = 0

    for offset, line in enumerate(text.splitlines()):
        lineno = start_line + offset
        m = re.match(r"^[ \t]{0,3}(`{3,}|~{3,})(.*)$", line)
        if m:
            marker, info = m.group(1), m.group(2)
            ch = marker[0]
            ln = len(marker)
            if fence_char is None:
                # Opening fence (info string on backtick fence cannot contain backticks)
                if ch == "~" or "`" not in info:
                    fence_char = ch
                    fence_len = ln
                    continue
            elif ch == fence_char and ln >= fence_len and not info.strip():
                fence_char = None
                fence_len = 0
                continue
        if fence_char is None:
            out.append((lineno, line))
    return out


def strip_inline_code(line: str) -> str:
    return re.sub(r"(`+)(.+?)\1", "", line)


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
        for md_path in sorted(abs_dir.rglob("*.md")):
            # Skip sub-directory READMEs owned by child specs (e.g. 02-field-notes/* vs 03-knowledge-base/*)
            parent_rel = md_path.parent.relative_to(root).as_posix()
            if parent_rel != rel_dir and parent_rel in DIR_TO_SPEC:
                continue
            if md_path.name == "README.md" and parent_rel == rel_dir:
                continue
            text = md_path.read_text(encoding="utf-8")
            meta, body, body_start = parse_frontmatter_with_offset(text)
            rel_posix = md_path.relative_to(root).as_posix()
            entries.append(
                {
                    "path": rel_posix,
                    "abs_path": md_path,
                    "dir_spec": spec,
                    "meta": meta,
                    "body": body,
                    "body_start": body_start,
                }
            )
    entries.sort(
        key=lambda e: natural_id_sort_key(str((e["meta"] or {}).get("id", e["path"])))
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
# Gate 1: GitHub Actions Supply-Chain Security Gate (Zero Indent/Comment Bypasses)
# ---------------------------------------------------------------------------

SHA40_USES_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}$")
UNSAFE_PKG_INSTALL_RE = re.compile(
    r"\b(?:npm\s+(?:install|i)\b|pnpm\s+(?:install|i)\b|yarn\s+install\b)"
)
DANGEROUS_TRIGGERS_RE = re.compile(r"^\s*(?:pull_request_target|workflow_run)\s*:")


def _strip_yaml_comment(s: str) -> str:
    in_q: str | None = None
    for idx, ch in enumerate(s):
        if in_q:
            if ch == in_q:
                in_q = None
        elif ch in ('"', "'"):
            in_q = ch
        elif ch == "#" and (idx == 0 or s[idx - 1].isspace()):
            return s[:idx].rstrip()
    return s.rstrip()


def _audit_run_script_line(rel: str, lineno: int, cmd_line: str, errors: list[str]) -> None:
    if "${{" in cmd_line:
        errors.append(
            f"[{rel}:{lineno}] Security: Untrusted '${{{{ ... }}}}' interpolation inside `run:` shell script is forbidden."
        )
    cleaned = _strip_yaml_comment(cmd_line)
    if UNSAFE_PKG_INSTALL_RE.search(cleaned):
        errors.append(
            f"[{rel}:{lineno}] Security: Use locked `npm ci --ignore-scripts` instead of mutable install in CI."
        )


def check_github_workflows(root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    wf_dir = root / ".github" / "workflows"
    actions_dir = root / ".github" / "actions"

    wf_files: list[pathlib.Path] = []
    if wf_dir.exists():
        wf_files.extend(sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml"))))

    # Also check local composite actions if any exist
    if actions_dir.exists():
        for act in sorted(list(actions_dir.rglob("*.yml")) + list(actions_dir.rglob("*.yaml"))):
            rel_act = act.relative_to(root).as_posix()
            for idx, raw_line in enumerate(act.read_text(encoding="utf-8").splitlines(), 1):
                clean = _strip_yaml_comment(raw_line).strip()
                uses_m = re.match(r"^(?:-\s+)?uses:\s*(.+)$", clean)
                if uses_m:
                    target = uses_m.group(1).strip().strip("'\"")
                    if not target.startswith("./") and not SHA40_USES_RE.match(target):
                        errors.append(
                            f"[{rel_act}:{idx}] Security: Composite action `{target}` MUST be pinned to a 40-char commit SHA."
                        )

    for wf in wf_files:
        rel = wf.relative_to(root).as_posix()
        lines = wf.read_text(encoding="utf-8").splitlines()

        top_permissions_values: list[str] = []
        in_top_permissions_map = False
        in_on_block = False

        in_jobs = False
        job_indent: int | None = None
        current_job: str | None = None
        job_timeouts: dict[str, bool] = {}

        in_run_block = False
        run_indent = 0

        checkout_active = False
        checkout_step_indent = 0
        checkout_has_persist_false = False
        checkout_line = 0

        for idx, raw_line in enumerate(lines, 1):
            if not raw_line.strip() or raw_line.lstrip().startswith("#"):
                continue
            indent = len(raw_line) - len(raw_line.lstrip(" "))
            clean_line = _strip_yaml_comment(raw_line)
            stripped = clean_line.strip()
            if not stripped:
                continue

            # 1. Handle multiline `run:` continuation block
            if in_run_block:
                if indent > run_indent:
                    _audit_run_script_line(rel, idx, raw_line, errors)
                    continue
                in_run_block = False

            # 2. Flush pending `actions/checkout` step if leaving current step scope
            if checkout_active and (
                indent < checkout_step_indent
                or (indent == checkout_step_indent and stripped.startswith("- "))
            ):
                if not checkout_has_persist_false:
                    errors.append(
                        f"[{rel}:{checkout_line}] Security: `actions/checkout` must set `persist-credentials: false`."
                    )
                checkout_active = False

            # 3. Reject write-all / excessive permissions anywhere
            if re.match(r"^permissions:\s*write-all\b", stripped) or re.match(
                r"^contents:\s*write\b", stripped
            ):
                errors.append(
                    f"[{rel}:{idx}] Security: Excessive permission `{stripped}` is forbidden."
                )

            # 4. Top-level keys (indent == 0)
            if indent == 0:
                in_top_permissions_map = False
                in_on_block = False
                if stripped.startswith("permissions:"):
                    rhs = stripped.split(":", 1)[1].strip()
                    top_permissions_values.append(rhs)
                    if not rhs:
                        in_top_permissions_map = True
                elif stripped.startswith("on:") or stripped.startswith("'on':") or stripped.startswith('"on":'):
                    rhs = stripped.split(":", 1)[1].strip()
                    in_on_block = True
                    if "pull_request_target" in rhs or "workflow_run" in rhs:
                        errors.append(
                            f"[{rel}:{idx}] Security: High-risk trigger in `{stripped}` requires explicit isolation."
                        )
                in_jobs = stripped == "jobs:"
                job_indent = None
                current_job = None
                continue

            if in_top_permissions_map and indent > 0:
                top_permissions_values.append(stripped)

            if in_on_block and indent > 0 and DANGEROUS_TRIGGERS_RE.match(clean_line):
                errors.append(
                    f"[{rel}:{idx}] Security: High-risk trigger `{stripped}` is forbidden."
                )

            # 5. Track jobs & dynamic job indentation
            if in_jobs:
                if job_indent is None and stripped.endswith(":") and not stripped.startswith("-"):
                    job_indent = indent
                if job_indent is not None and indent == job_indent and stripped.endswith(":") and not stripped.startswith("-"):
                    current_job = stripped[:-1].strip()
                    job_timeouts[current_job] = False
                    continue
                if (
                    current_job is not None
                    and job_indent is not None
                    and indent > job_indent
                    and stripped.startswith("timeout-minutes:")
                ):
                    val = stripped.split(":", 1)[1].strip()
                    if val.isdigit() and int(val) > 0:
                        job_timeouts[current_job] = True

            # 6. Check `uses:`
            uses_m = re.match(r"^(-\s+)?uses:\s*(.+)$", stripped)
            if uses_m:
                is_list_item = bool(uses_m.group(1))
                step_base_indent = indent if is_list_item else max(0, indent - 2)
                raw_target = uses_m.group(2).strip().strip("'\"")
                if not raw_target.startswith("./") and not SHA40_USES_RE.match(raw_target):
                    errors.append(
                        f"[{rel}:{idx}] Security: Action `{raw_target}` MUST be pinned to a full 40-char lowercase commit SHA."
                    )
                if raw_target.startswith("actions/checkout@"):
                    checkout_active = True
                    checkout_step_indent = step_base_indent
                    checkout_has_persist_false = False
                    checkout_line = idx

            if checkout_active and indent > checkout_step_indent and re.match(
                r"^persist-credentials:\s*false$", stripped
            ):
                checkout_has_persist_false = True

            # 7. Check `run:` (inline, block `|`/`>`/`|2`, or plain multiline `run:`)
            run_m = re.match(r"^(-\s+)?run:\s*(.*)$", stripped)
            if run_m:
                rhs_clean = run_m.group(2).strip()
                # Also inspect raw_line RHS before comment stripping in case `${{` appeared after `#`? No, `${{` is evaluated by GitHub BEFORE shell sees `#`!!
                raw_rhs = raw_line.split("run:", 1)[1].strip()
                if "${{" in raw_rhs:
                    errors.append(
                        f"[{rel}:{idx}] Security: Untrusted '${{{{ ... }}}}' interpolation inside `run:` is forbidden."
                    )
                if not rhs_clean or re.match(r"^[|>][0-9+-]*$", rhs_clean):
                    in_run_block = True
                    run_indent = indent if not run_m.group(1) else indent + 2
                    # Note: if `- run: |`, step key indent is `indent + 2`, shell lines have indent > `indent`
                    run_indent = indent
                else:
                    if UNSAFE_PKG_INSTALL_RE.search(rhs_clean):
                        errors.append(
                            f"[{rel}:{idx}] Security: Use locked `npm ci --ignore-scripts` instead of mutable install in CI."
                        )

        if checkout_active and not checkout_has_persist_false:
            errors.append(
                f"[{rel}:{checkout_line}] Security: `actions/checkout` must set `persist-credentials: false`."
            )

        if top_permissions_values != ["{}"]:
            errors.append(
                f"[{rel}] Security: Workflow must declare a single top-level `permissions: {{}}` (default deny-all)."
            )

        if not job_timeouts:
            errors.append(f"[{rel}] Security: Workflow defines no valid jobs.")
        for job_name, has_timeout in job_timeouts.items():
            if not has_timeout:
                errors.append(
                    f"[{rel}] Security: Job `{job_name}` must explicitly set `timeout-minutes`."
                )

    return errors


# ---------------------------------------------------------------------------
# Gate 2: Public-Repo Secret, PII, Webhook & Host-Path Leak Gate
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
        rel_parts = path.relative_to(root).parts
        if _is_ignored_rel_path(rel_parts):
            continue
        if path.is_symlink():
            errors.append(
                f"[{path.relative_to(root).as_posix()}] Security: Symlinks inside repository are forbidden."
            )
            continue
        if not path.is_file():
            continue
        if path.suffix.lower() in {
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".webp",
            ".ico",
            ".woff",
            ".woff2",
        }:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        errors.extend(scan_text_for_leaks(text, path.relative_to(root).as_posix()))
    return errors


# ---------------------------------------------------------------------------
# Gate 3: Knowledge Base Schema, Section Content & Index Freshness Gate
# ---------------------------------------------------------------------------

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def check_kb_entries(root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    entries = load_all_entries(root)
    seen_ids: dict[str, str] = {}

    for item in entries:
        rel = item["path"]
        meta = item["meta"]
        spec: CardSpec = item["dir_spec"]

        # Reject accidental subdirectories inside a leaf KB directory
        if item["abs_path"].parent.relative_to(root).as_posix() != spec.rel_dir:
            errors.append(
                f"[{rel}] Schema: Unexpected nested file inside `{spec.rel_dir}`; place cards directly in `{spec.rel_dir}/`."
            )

        if meta is None:
            errors.append(f"[{rel}] Schema: Missing YAML frontmatter block (`--- ... ---`).")
            continue

        for req_field in ("id", "type", "title", "date", "status", "domains", "tags", "related"):
            if req_field not in meta:
                errors.append(f"[{rel}] Schema: Missing required frontmatter field `{req_field}`.")

        for list_field in ("domains", "tags", "related"):
            if list_field in meta and not isinstance(meta[list_field], list):
                errors.append(
                    f"[{rel}] Schema: Frontmatter field `{list_field}` must be a YAML list `[...]`."
                )

        cid = str(meta.get("id", "")).strip()
        ctype = str(meta.get("type", "")).strip()
        title = str(meta.get("title", "")).strip()
        date_val = str(meta.get("date", "")).strip()
        status_val = str(meta.get("status", "")).strip()

        if not title:
            errors.append(f"[{rel}] Schema: `title` must be non-empty.")
        if not status_val:
            errors.append(f"[{rel}] Schema: `status` must be non-empty.")
        if not ISO_DATE_RE.match(date_val):
            errors.append(f"[{rel}] Schema: `date: {date_val}` must be `YYYY-MM-DD`.")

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

        # Parse headings outside code fences and verify H1 + non-empty required H2 sections
        non_fenced = iter_non_fenced_lines(item["body"], item["body_start"])
        has_h1 = any(re.match(r"^#\s+\S+", ln) for _, ln in non_fenced)
        if not has_h1:
            errors.append(f"[{rel}] Schema: Missing `# <ID>：<Title>` H1 heading in Markdown body.")

        sections_content: list[tuple[str, list[str]]] = []
        current_sec: tuple[str, list[str]] | None = None
        for _, ln in non_fenced:
            h2_m = re.match(r"^##\s+(.+)$", ln)
            if h2_m:
                if current_sec is not None:
                    sections_content.append(current_sec)
                current_sec = (h2_m.group(1).strip(), [])
            elif current_sec is not None:
                s = ln.strip()
                if s and s != "---":
                    current_sec[1].append(s)
        if current_sec is not None:
            sections_content.append(current_sec)

        for req_sec in spec.required_sections:
            matched = [lines_acc for heading, lines_acc in sections_content if req_sec in heading]
            if not matched:
                errors.append(
                    f"[{rel}] Slow-Thinking Gate: Missing required section heading containing `{req_sec}`."
                )
            elif not any(lines_acc for lines_acc in matched):
                errors.append(
                    f"[{rel}] Slow-Thinking Gate: Section `{req_sec}` cannot be empty."
                )

    # Cross-reference validation (`related` and `superseded_by`)
    for item in entries:
        meta = item["meta"]
        if not meta:
            continue
        rel = item["path"]
        cid = str(meta.get("id", ""))
        rel_list = meta.get("related", [])
        if isinstance(rel_list, list):
            for ref_id in rel_list:
                if ref_id not in seen_ids:
                    errors.append(
                        f"[{rel}] Reference: `related` points to non-existent ID `{ref_id}`."
                    )
        sup_by = str(meta.get("superseded_by", "")).strip()
        if sup_by:
            if sup_by == cid:
                errors.append(f"[{rel}] Reference: `{cid}` cannot supersede itself.")
            elif sup_by not in seen_ids:
                errors.append(
                    f"[{rel}] Reference: `superseded_by` points to non-existent ID `{sup_by}`."
                )

    # Index freshness check (if .vitepress/kb-index.json exists on disk)
    idx_file = root / ".vitepress" / "kb-index.json"
    if entries and idx_file.exists():
        try:
            idx_data = json.loads(idx_file.read_text(encoding="utf-8"))
            indexed_map = {
                e["id"]: (e["title"], e["status"], e["path"])
                for e in idx_data.get("entries", [])
            }
            live_map = {
                str(e["meta"]["id"]): (
                    str(e["meta"].get("title", "")),
                    str(e["meta"].get("status", "")),
                    e["path"],
                )
                for e in entries
                if e["meta"] and "id" in e["meta"]
            }
            if indexed_map != live_map:
                errors.append(
                    "[.vitepress/kb-index.json] Stale Index: Run `python3 scripts/kb.py reindex` to sync catalog and README/STATUS indexes."
                )
        except Exception as exc:
            errors.append(f"[.vitepress/kb-index.json] Invalid JSON index: {exc}")

    return errors


# ---------------------------------------------------------------------------
# Gate 4: Markdown Links, Vue-Compiler Safety & Optional Built Dist HTML Audit
# ---------------------------------------------------------------------------

MD_LINK_RE = re.compile(r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(([^)]+)\)")
RAW_NON_ASCII_TAG_RE = re.compile(r"<[^\x00-\x7F][^>]*>")
HTML_TAG_RE = re.compile(r"</?([A-Za-z][A-Za-z0-9_-]*)\b[^>]*>")
HTML_HREF_RE = re.compile(r'\bhref="([^"]+)"')


def check_markdown_and_links(root: pathlib.Path, check_dist: bool = False) -> list[str]:
    errors: list[str] = []
    resolved_root = root.resolve()

    for md in sorted(root.rglob("*.md")):
        rel_parts = md.relative_to(root).parts
        if _is_ignored_rel_path(rel_parts) or ".vitepress" in rel_parts:
            continue
        rel = md.relative_to(root).as_posix()
        is_vitepress_page = (
            rel_parts[0] not in {"skills", "scripts", "tests"} and rel != "AGENTS.md"
        )
        text = md.read_text(encoding="utf-8")
        _, body, body_start = parse_frontmatter_with_offset(text)

        # Strip HTML comments while preserving line count
        body_no_comments = re.sub(
            r"<!--[\s\S]*?-->",
            lambda m: "\n" * m.group(0).count("\n"),
            body,
        )

        for lineno, line in iter_non_fenced_lines(body_no_comments, body_start):
            no_code = strip_inline_code(line)
            for m in MD_LINK_RE.finditer(no_code):
                raw_target = m.group(1).strip()
                # Strip optional link title `(path "title")`
                target_path_part = raw_target.split()[0] if raw_target else ""
                target_no_frag = target_path_part.split("#", 1)[0].strip()
                if not target_no_frag or target_no_frag.startswith(
                    ("http://", "https://", "mailto:")
                ):
                    continue
                unquoted = urllib.parse.unquote(target_no_frag)
                if unquoted.startswith("/"):
                    errors.append(
                        f"[{rel}:{lineno}] Broken Link: `{target_no_frag}` uses absolute root path; use relative `.md` path."
                    )
                    continue
                resolved = (md.parent / unquoted).resolve()
                if not resolved.is_relative_to(resolved_root):
                    errors.append(
                        f"[{rel}:{lineno}] Security: Link `{target_no_frag}` escapes repository root."
                    )
                elif not resolved.exists():
                    errors.append(
                        f"[{rel}:{lineno}] Broken Link: `{target_no_frag}` does not exist."
                    )
                elif resolved.is_dir():
                    errors.append(
                        f"[{rel}:{lineno}] Broken Link: `{target_no_frag}` points to a directory; link explicitly to `{target_no_frag.rstrip('/')}/README.md`."
                    )

            if is_vitepress_page:
                if RAW_NON_ASCII_TAG_RE.search(no_code):
                    errors.append(
                        f"[{rel}:{lineno}] VitePress Safety: Unescaped `<非ASCII...>` breaks Vue compiler; use `【...】` or backticks."
                    )
                if "{{" in no_code:
                    errors.append(
                        f"[{rel}:{lineno}] VitePress Safety: Bare `{{{{ ... }}}}` outside backticks is parsed by Vue; wrap in backticks."
                    )
                # Detect unquoted custom XML/prompt tags like <tool_call> or <system_prompt>
                no_autolinks = re.sub(r"<(?:https?:|mailto:)[^>]+>", "", no_code)
                for tag_m in HTML_TAG_RE.finditer(no_autolinks):
                    tag_name = tag_m.group(1).lower()
                    if tag_name not in ALLOWED_HTML_TAGS:
                        errors.append(
                            f"[{rel}:{lineno}] VitePress Safety: Bare tag `<{tag_m.group(1)}>` outside backticks breaks Vue compiler; wrap in backticks."
                        )

    if check_dist:
        dist_dir = (root / ".vitepress" / "dist").resolve()
        if not dist_dir.exists():
            errors.append(
                "[.vitepress/dist] Build output missing for `--check-dist`; run `npm run docs:build` first."
            )
        else:
            repo_name = os.environ.get("GITHUB_REPOSITORY", "").split("/")[-1]
            is_user_site = repo_name.endswith(".github.io")
            site_base = os.environ.get("VITEPRESS_BASE") or (
                f"/{urllib.parse.quote(repo_name)}/"
                if os.environ.get("GITHUB_ACTIONS") and repo_name and not is_user_site
                else "/"
            )
            if not site_base.endswith("/"):
                site_base += "/"

            for html_file in sorted(dist_dir.rglob("*.html")):
                rel_html = html_file.relative_to(resolved_root).as_posix()
                html_text = html_file.read_text(encoding="utf-8")
                for hm in HTML_HREF_RE.finditer(html_text):
                    href = hm.group(1).split("#", 1)[0].split("?", 1)[0].strip()
                    if not href or href.startswith(
                        ("http://", "https://", "mailto:", "javascript:", "data:")
                    ):
                        continue
                    unq = urllib.parse.unquote(href)
                    if unq.startswith("/"):
                        decoded_base = urllib.parse.unquote(site_base)
                        if decoded_base != "/" and unq.startswith(decoded_base):
                            rel_from_dist = unq[len(decoded_base) :]
                        elif decoded_base != "/" and unq + "/" == decoded_base:
                            rel_from_dist = ""
                        else:
                            rel_from_dist = unq.lstrip("/")
                        cand = (dist_dir / rel_from_dist).resolve()
                    else:
                        cand = (html_file.parent / unq).resolve()
                    if cand.is_dir():
                        cand = cand / "index.html"
                    elif not cand.suffix and not cand.exists():
                        cand = cand.with_suffix(".html")
                    if not cand.exists():
                        errors.append(
                            f"[{rel_html}] Built HTML 404 Link: `href=\"{href}\"` -> missing in dist."
                        )

    return errors


def verify_repo(root: pathlib.Path, check_dist: bool = False) -> tuple[bool, list[str]]:
    all_errors: list[str] = []
    all_errors.extend(check_github_workflows(root))
    all_errors.extend(check_sensitive_leaks(root))
    all_errors.extend(check_kb_entries(root))
    all_errors.extend(check_markdown_and_links(root, check_dist=check_dist))
    return (len(all_errors) == 0), all_errors


# ---------------------------------------------------------------------------
# Deterministic Auto-Indexing with Bidirectional Backlinks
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
        domains_raw = meta.get("domains", [])
        tags_raw = meta.get("tags", [])
        related_raw = meta.get("related", [])
        record: dict[str, Any] = {
            "id": cid,
            "type": str(meta.get("type", "")),
            "title": str(meta.get("title", "")),
            "date": str(meta.get("date", "")),
            "status": str(meta.get("status", "")),
            "domains": list(domains_raw) if isinstance(domains_raw, list) else [],
            "tags": list(tags_raw) if isinstance(tags_raw, list) else [],
            "related": list(related_raw) if isinstance(related_raw, list) else [],
            "backlinks": [],
            "superseded_by": str(meta.get("superseded_by", "")),
            "path": item["path"],
        }
        by_id[cid] = record
        catalog.append(record)

    catalog.sort(key=lambda r: natural_id_sort_key(r["id"]))

    # Compute bidirectional backlinks across the knowledge graph
    backlink_sets: dict[str, set[str]] = {cid: set() for cid in by_id}
    for rec in catalog:
        src_id = rec["id"]
        for target_id in rec["related"]:
            if target_id in backlink_sets and target_id != src_id:
                backlink_sets[target_id].add(src_id)
        sup = rec["superseded_by"]
        if sup and sup in backlink_sets and sup != src_id:
            backlink_sets[sup].add(src_id)

    for rec in catalog:
        rec["backlinks"] = sorted(backlink_sets[rec["id"]], key=natural_id_sort_key)

    vp_dir = root / ".vitepress"
    vp_dir.mkdir(parents=True, exist_ok=True)
    index_payload = {
        "schema_version": 2,
        "total_entries": len(catalog),
        "entries": catalog,
    }
    (vp_dir / "kb-index.json").write_text(
        json.dumps(index_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Update per-directory README.md auto-index blocks (merging forward + reverse links)
    for rel_dir, spec in DIR_TO_SPEC.items():
        readme_path = root / rel_dir / "README.md"
        dir_entries = [e for e in catalog if e["type"] == spec.type_name]
        if not dir_entries:
            inner = f"- *（暂无 `{spec.prefix}-xxx` 条目，可通过全局 `agent-kb` Skill 或 `scripts/kb.py ingest` 自动入库）*"
        elif spec.type_name in {"JOURNEY", "ADR"}:
            rows = [
                "| 编号 | 主题 | 状态 | 日期 | 双向关联脉络 |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
            for e in dir_entries:
                fname = pathlib.Path(e["path"]).name
                linked_ids = list(dict.fromkeys(e["related"] + e["backlinks"]))
                rel_links = []
                for rid in linked_ids:
                    if rid in by_id:
                        target_link = relative_md_link(
                            readme_path.parent, root / by_id[rid]["path"]
                        )
                        rel_links.append(f"[{rid}]({target_link})")
                rel_cell = " · ".join(rel_links) if rel_links else "-"
                rows.append(
                    f"| [{e['id']}](./{fname}) | {escape_md_table_cell(e['title'])} | `{escape_md_table_cell(e['status'])}` | {e['date']} | {rel_cell} |"
                )
            inner = "\n".join(rows)
        else:
            bullets = []
            for e in dir_entries:
                fname = pathlib.Path(e["path"]).name
                domains_str = " / ".join(e["domains"]) if e["domains"] else spec.type_name
                linked_ids = list(dict.fromkeys(e["related"] + e["backlinks"]))
                link_suffix = ""
                if linked_ids:
                    md_refs = [
                        f"[{rid}]({relative_md_link(readme_path.parent, root / by_id[rid]['path'])})"
                        for rid in linked_ids
                        if rid in by_id
                    ]
                    if md_refs:
                        link_suffix = f" · 关联 {' / '.join(md_refs)}"
                bullets.append(
                    f"- [{e['id']}：{e['title']}](./{fname})（`{e['status']}` · {domains_str} · {e['date']}{link_suffix}）"
                )
            inner = "\n".join(bullets)
        replace_auto_block(readme_path, inner)

    # Update root STATUS.md auto-index block (covering ALL 10 card types -> exact sum invariant!)
    status_path = root / "STATUS.md"
    counts = {t: 0 for t in CARD_SPECS}
    for e in catalog:
        counts[e["type"]] = counts.get(e["type"], 0) + 1
    summary_line = (
        f"- **当前沉淀总量**：共 **{len(catalog)}** 篇（"
        f"💡 闪念 `{counts['SPARK']}` · "
        f"🧭 推演 `{counts['JOURNEY']}` · "
        f"✅ 好经验 `{counts['WIN']}` · "
        f"🪤 踩坑 `{counts['PITFALL']}` · "
        f"🔭 新发现 `{counts['DISCOVERY']}` · "
        f"🎯 场景 `{counts['SCENARIO']}` · "
        f"🏗️ 架构 `{counts['ARCH']}` · "
        f"⚙️ 工程 `{counts['ENG']}` · "
        f"⚖️ 决策 `{counts['ADR']}` · "
        f"🏆 最佳实践 `{counts['BP']}`）"
    )
    recent = sorted(
        catalog,
        key=lambda r: (r["date"], natural_id_sort_key(r["id"])[1], r["id"]),
        reverse=True,
    )[:12]
    recent_rows = [
        summary_line,
        "",
        "| 编号 | 类型 | 标题 | 状态 | 更新日期 |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for e in recent:
        recent_rows.append(
            f"| [{e['id']}](./{e['path']}) | `{e['type']}` | {escape_md_table_cell(e['title'])} | `{escape_md_table_cell(e['status'])}` | {e['date']} |"
        )
    replace_auto_block(status_path, "\n".join(recent_rows))
    return index_payload


# ---------------------------------------------------------------------------
# Hybrid English + Chinese CJK Bigram Search & Matched-Snippet Extraction
# ---------------------------------------------------------------------------

QUERY_SEGMENT_RE = re.compile(r"[\u4e00-\u9fff]+|[a-z0-9][a-z0-9._-]*")


def _extract_query_units(query: str) -> list[tuple[str, list[str]]]:
    """Return list of (exact_unit, cjk_bigrams_if_len_gt_2)."""
    units: list[tuple[str, list[str]]] = []
    for m in QUERY_SEGMENT_RE.finditer(query.lower()):
        seg = m.group(0)
        if re.match(r"^[\u4e00-\u9fff]+$", seg) and len(seg) > 2:
            bigrams = [seg[i : i + 2] for i in range(len(seg) - 1)]
            units.append((seg, bigrams))
        else:
            units.append((seg, []))
    return units


def search_entries(
    root: pathlib.Path, query: str, card_type: str | None = None, limit: int = 8
) -> list[dict[str, Any]]:
    units = _extract_query_units(query)
    idx_file = root / ".vitepress" / "kb-index.json"
    backlinks_map: dict[str, list[str]] = {}
    if idx_file.exists():
        try:
            for e in json.loads(idx_file.read_text(encoding="utf-8")).get("entries", []):
                backlinks_map[e["id"]] = e.get("backlinks", [])
        except Exception:
            pass

    results: list[tuple[int, dict[str, Any]]] = []
    for item in load_all_entries(root):
        meta = item["meta"] or {}
        ctype = str(meta.get("type", ""))
        if card_type and ctype != card_type.upper():
            continue

        cid = str(meta.get("id", ""))
        title = str(meta.get("title", ""))
        tags_list = meta.get("tags", []) if isinstance(meta.get("tags"), list) else []
        domains_list = meta.get("domains", []) if isinstance(meta.get("domains"), list) else []
        rel_list = meta.get("related", []) if isinstance(meta.get("related"), list) else []
        body = item["body"]

        hay_title = f"{cid} {title}".lower()
        hay_meta = f"{' '.join(tags_list)} {' '.join(domains_list)}".lower()
        hay_body = body.lower()
        hay_all = f"{hay_title} {hay_meta} {hay_body}"

        score = 0
        matched_units = 0
        probe_terms: list[str] = []

        if not units:
            score = 1
        else:
            for exact, bigrams in units:
                unit_score = 0
                if exact in hay_title:
                    unit_score += 14
                    probe_terms.append(exact)
                if exact in hay_meta:
                    unit_score += 8
                    probe_terms.append(exact)
                if exact in hay_body:
                    unit_score += 3
                    probe_terms.append(exact)

                if unit_score == 0 and bigrams:
                    matched_bg = [bg for bg in bigrams if bg in hay_all]
                    # Require >= 2 bigrams (e.g. "上下" + "稀释" in "上下文抗稀释") to avoid single-bigram noise
                    if len(matched_bg) >= 2:
                        probe_terms.extend(matched_bg)
                        for bg in matched_bg:
                            if bg in hay_title:
                                unit_score += 4
                            elif bg in hay_meta:
                                unit_score += 2
                            else:
                                unit_score += 1

                if unit_score > 0:
                    matched_units += 1
                    score += unit_score

            if matched_units > 1:
                score += matched_units * 6

        if score > 0:
            snippet = ""
            fallback_snippet = ""
            for _, raw_ln in iter_non_fenced_lines(body, 1):
                s = raw_ln.strip()
                if not s or s.startswith(("#", "---")) or re.match(
                    r"^- \*\*(?:日期|类型|状态|所属领域|关联脉络|记录时间|置信度)\*\*：", s
                ):
                    continue
                if not fallback_snippet:
                    fallback_snippet = s[:150]
                low_s = s.lower()
                if probe_terms and any(pt in low_s for pt in probe_terms):
                    snippet = s[:150]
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
                        "tags": list(tags_list),
                        "related": list(rel_list),
                        "backlinks": backlinks_map.get(cid, []),
                        "path": item["path"],
                        "snippet": snippet or fallback_snippet,
                    },
                )
            )

    results.sort(key=lambda pair: (-pair[0], natural_id_sort_key(pair[1]["id"])))
    return [r for _, r in results[:limit]]


# ---------------------------------------------------------------------------
# Git Isolated Commit Helper + Ingest / Update / Supersede / Sync
# ---------------------------------------------------------------------------


def _snapshot_files(paths: list[pathlib.Path]) -> dict[pathlib.Path, str | None]:
    return {p: (p.read_text(encoding="utf-8") if p.exists() else None) for p in paths}


def _restore_files(backups: dict[pathlib.Path, str | None]) -> None:
    for p, orig in backups.items():
        if orig is None:
            if p.exists():
                p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(orig, encoding="utf-8")


def _all_index_files(root: pathlib.Path) -> list[pathlib.Path]:
    files = [root / "STATUS.md", root / ".vitepress" / "kb-index.json"]
    for spec in CARD_SPECS.values():
        files.append(root / spec.rel_dir / "README.md")
    return files


def _commit_isolated_paths(
    root: pathlib.Path,
    abs_paths: list[pathlib.Path],
    commit_msg: str,
    push: bool = False,
) -> str:
    """Commit ONLY the specified paths without sweeping unrelated staged index changes."""
    branch = subprocess.check_output(
        ["git", "symbolic-ref", "--short", "HEAD"], cwd=root, text=True
    ).strip()
    existing_rel = [
        p.relative_to(root).as_posix() for p in dict.fromkeys(abs_paths) if p.exists()
    ]
    # Mark untracked files with intent-to-add (-N) so `git commit --only -- <paths>` accepts them
    # without staging or committing any other files in the user's index!
    subprocess.run(["git", "add", "-N", "--", *existing_rel], cwd=root, check=True)
    # Check if any of the target paths actually changed relative to HEAD
    diff_proc = subprocess.run(
        ["git", "diff", "--quiet", "HEAD", "--", *existing_rel], cwd=root
    )
    if diff_proc.returncode != 0:
        subprocess.run(
            ["git", "commit", "--only", "-m", commit_msg, "--", *existing_rel],
            cwd=root,
            check=True,
        )
    commit_sha = subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"], cwd=root, text=True
    ).strip()
    if push:
        subprocess.run(["git", "push", "origin", branch], cwd=root, check=True)
    return commit_sha


def _build_header_block(
    root: pathlib.Path,
    spec: CardSpec,
    cid: str,
    meta: dict[str, Any],
    target_dir: pathlib.Path,
) -> list[str]:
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
    return header_lines


def render_entry_markdown(
    root: pathlib.Path,
    spec: CardSpec,
    cid: str,
    meta: dict[str, Any],
    payload: dict[str, Any],
    target_dir: pathlib.Path,
) -> str:
    header_lines = _build_header_block(root, spec, cid, meta, target_dir)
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
        raise ValueError(
            "Payload must provide either `sections` (object) or `body_markdown` (string)."
        )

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
    if not re.match(rf"^{re.escape(spec.prefix)}-\d{{3,}}$", cid):
        raise ValueError(
            f"Invalid `id`: '{cid}' (must match `{spec.prefix}-NNN`, e.g. `{spec.prefix}-001`)."
        )

    today = str(payload.get("date") or dt.date.today().isoformat()).strip()
    if not ISO_DATE_RE.match(today):
        raise ValueError(f"Invalid `date`: '{today}' (expected `YYYY-MM-DD`).")

    status = str(payload.get("status") or spec.default_status).strip()
    domains = [str(x).strip() for x in payload.get("domains", []) if str(x).strip()]
    tags = [str(x).strip() for x in payload.get("tags", []) if str(x).strip()]
    related = list(
        dict.fromkeys(str(x).strip() for x in payload.get("related", []) if str(x).strip())
    )

    if not domains:
        domains = [spec.type_name]
    if not tags:
        tags = [slug]

    existing_ids = {
        str(e["meta"]["id"])
        for e in load_all_entries(root)
        if e["meta"] and "id" in e["meta"]
    }
    if cid in existing_ids:
        raise ValueError(
            f"ID `{cid}` already exists; use `kb.py update --id {cid}` to evolve an existing card."
        )
    missing_refs = [r for r in related if r not in existing_ids]
    if missing_refs:
        raise ValueError(f"`related` references unknown IDs: {missing_refs}")

    target_dir = root / spec.rel_dir
    target_file = target_dir / f"{cid}-{slug}.md"
    if target_file.exists():
        raise ValueError(f"Target file `{target_file.relative_to(root)}` already exists on disk.")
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

    leaks = scan_text_for_leaks(rendered, rel_path)
    if leaks:
        raise ValueError("Sensitive leak check failed:\n  " + "\n  ".join(leaks))

    _, body_only = parse_frontmatter(rendered)
    headings = [
        m.group(1).strip()
        for _, ln in iter_non_fenced_lines(body_only, 1)
        if (m := re.match(r"^##\s+(.+)$", ln))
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

    touched = [target_file, *_all_index_files(root)]
    backups = _snapshot_files(touched)

    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        target_file.write_text(rendered, encoding="utf-8")
        reindex_repo(root)
        ok, errs = verify_repo(root)
        if not ok:
            raise RuntimeError("Repository verification failed:\n  " + "\n  ".join(errs))

        commit_sha = None
        if commit or push:
            commit_msg = f"{spec.commit_type}({cid}): {title}"
            commit_sha = _commit_isolated_paths(root, touched, commit_msg, push=push)
    except Exception:
        _restore_files(backups)
        raise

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


def _upsert_markdown_section(body: str, heading: str, new_content: str) -> str:
    """Replace existing `## <heading_prefix>` section or append cleanly at the end."""
    sec_key_prefix = heading.split("（", 1)[0].strip()
    lines = body.splitlines()
    start_idx: int | None = None
    end_idx = len(lines)

    for idx, ln in enumerate(lines):
        m = re.match(r"^##\s+(.+)$", ln)
        if m:
            if start_idx is None and sec_key_prefix in m.group(1):
                start_idx = idx
            elif start_idx is not None:
                end_idx = idx
                break

    block = f"## {heading}\n\n{new_content.strip()}"
    if start_idx is not None:
        # Trim trailing `---` before next section so we keep clean separators
        while end_idx > start_idx and lines[end_idx - 1].strip() in ("", "---"):
            end_idx -= 1
        replaced = lines[:start_idx] + block.splitlines() + ["", "---", ""] + lines[end_idx:]
        return "\n".join(replaced).strip() + "\n"
    return body.rstrip() + "\n\n---\n\n" + block + "\n"


def update_entry(
    root: pathlib.Path,
    cid: str,
    payload: dict[str, Any],
    commit: bool = False,
    push: bool = False,
) -> dict[str, Any]:
    entries = {
        str(e["meta"]["id"]): e
        for e in load_all_entries(root)
        if e["meta"] and "id" in e["meta"]
    }
    if cid not in entries:
        raise ValueError(f"Entry `{cid}` not found.")

    item = entries[cid]
    spec: CardSpec = item["dir_spec"]
    card_path: pathlib.Path = item["abs_path"]
    meta = dict(item["meta"])
    body: str = item["body"]

    if payload.get("status"):
        new_status = str(payload["status"]).strip()
        meta["status"] = new_status
        if re.search(r"^- \*\*(?:状态|置信度)\*\*：.*$", body, flags=re.MULTILINE):
            body = re.sub(
                r"^- \*\*(?:状态|置信度)\*\*：.*$",
                f"- **状态**：`{new_status}`",
                body,
                count=1,
                flags=re.MULTILINE,
            )

    add_related = [
        str(x).strip() for x in payload.get("add_related", []) if str(x).strip()
    ]
    if add_related:
        missing = [r for r in add_related if r not in entries or r == cid]
        if missing:
            raise ValueError(f"Invalid or unknown IDs in `add_related`: {missing}")
        merged_rel = list(dict.fromkeys(list(meta.get("related", [])) + add_related))
        meta["related"] = merged_rel
        rel_links = [
            f"[{rid}]({relative_md_link(card_path.parent, entries[rid]['abs_path'])})"
            for rid in merged_rel
            if rid in entries
        ]
        rel_line = f"- **关联脉络**：{' · '.join(rel_links)}"
        if re.search(r"^- \*\*(?:关联脉络|关联推演|经验溯源|起点闪念)\*\*：.*$", body, flags=re.MULTILINE):
            body = re.sub(
                r"^- \*\*(?:关联脉络|关联推演|经验溯源|起点闪念)\*\*：.*$",
                rel_line,
                body,
                count=1,
                flags=re.MULTILINE,
            )
        else:
            body = re.sub(
                r"(^- \*\*状态\*\*：.*$)",
                rf"\1\n{rel_line}",
                body,
                count=1,
                flags=re.MULTILINE,
            )

    if payload.get("add_tags"):
        extra_tags = [str(x).strip() for x in payload["add_tags"] if str(x).strip()]
        meta["tags"] = list(dict.fromkeys(list(meta.get("tags", [])) + extra_tags))

    if isinstance(payload.get("sections"), dict):
        tmpl_map = dict(spec.section_templates)
        for sec_key, sec_val in payload["sections"].items():
            val_str = str(sec_val).strip()
            if not val_str:
                continue
            heading = tmpl_map.get(sec_key, sec_key)
            body = _upsert_markdown_section(body, heading, val_str)

    meta["date"] = str(payload.get("date") or dt.date.today().isoformat()).strip()
    updated_text = dump_frontmatter(meta) + "\n" + body.lstrip("\n")

    leaks = scan_text_for_leaks(updated_text, item["path"])
    if leaks:
        raise ValueError("Sensitive leak check failed:\n  " + "\n  ".join(leaks))

    touched = [card_path, *_all_index_files(root)]
    backups = _snapshot_files(touched)
    try:
        card_path.write_text(updated_text, encoding="utf-8")
        reindex_repo(root)
        ok, errs = verify_repo(root)
        if not ok:
            raise RuntimeError("Repository verification failed:\n  " + "\n  ".join(errs))

        commit_sha = None
        if commit or push:
            msg = f"{spec.commit_type}({cid}): update status/notes ({meta['status']})"
            commit_sha = _commit_isolated_paths(root, touched, msg, push=push)
    except Exception:
        _restore_files(backups)
        raise

    return {
        "updated": cid,
        "status": meta["status"],
        "related": meta.get("related", []),
        "path": item["path"],
        "commit": commit_sha,
        "pushed": push,
    }


def supersede_entry(
    root: pathlib.Path,
    old_id: str,
    new_id: str,
    reason: str,
    commit: bool = False,
    push: bool = False,
) -> dict[str, Any]:
    if old_id == new_id:
        raise ValueError(f"Entry `{old_id}` cannot supersede itself.")
    entries = {
        str(e["meta"]["id"]): e
        for e in load_all_entries(root)
        if e["meta"] and "id" in e["meta"]
    }
    if old_id not in entries:
        raise ValueError(f"Target entry `{old_id}` not found.")
    if new_id not in entries:
        raise ValueError(
            f"Replacement entry `{new_id}` must exist before marking `{old_id}` superseded."
        )

    old_item = entries[old_id]
    new_item = entries[new_id]
    old_path: pathlib.Path = old_item["abs_path"]

    meta = dict(old_item["meta"])
    meta["status"] = f"Superseded by {new_id}"
    meta["superseded_by"] = new_id
    if new_id not in meta.get("related", []):
        meta.setdefault("related", []).append(new_id)

    rel_link = relative_md_link(old_path.parent, new_item["abs_path"])
    today = dt.date.today().isoformat()
    banner_line = (
        f"> **⚠️ 认知演进说明（{today}）**：本结论已被 [{new_id}]({rel_link}) 演进替代。"
        f"当时失效前提 / 修正原因：{reason.strip()}"
    )

    body = old_item["body"]
    body = re.sub(
        r"^- \*\*(?:状态|置信度)\*\*：.*$",
        f"- **状态**：`Superseded by {new_id}`",
        body,
        count=1,
        flags=re.MULTILINE,
    )
    # Remove any prior evolution banner to guarantee strict idempotency
    body = re.sub(
        r"\n?> \*\*⚠️ 认知演进说明（[^）]+）\*\*：.*?\n",
        "\n",
        body,
    )

    hr_match = re.search(r"^[ \t]*---[ \t]*$", body, flags=re.MULTILINE)
    if hr_match:
        idx = hr_match.start()
        body = body[:idx].rstrip() + f"\n\n{banner_line}\n\n" + body[idx:]
    else:
        h1_match = re.search(r"^#\s+.+$", body, flags=re.MULTILINE)
        if h1_match:
            end_h1 = h1_match.end()
            body = body[:end_h1] + f"\n\n{banner_line}\n" + body[end_h1:]
        else:
            body = f"{banner_line}\n\n" + body

    updated_text = dump_frontmatter(meta) + "\n" + body.lstrip("\n")
    leaks = scan_text_for_leaks(updated_text, old_item["path"])
    if leaks:
        raise ValueError("Sensitive leak check failed:\n  " + "\n  ".join(leaks))

    touched = [old_path, *_all_index_files(root)]
    backups = _snapshot_files(touched)
    try:
        old_path.write_text(updated_text, encoding="utf-8")
        reindex_repo(root)
        ok, errs = verify_repo(root)
        if not ok:
            raise RuntimeError("Verification failed:\n  " + "\n  ".join(errs))

        commit_sha = None
        if commit or push:
            msg = f"decision({old_id}): mark superseded by {new_id}"
            commit_sha = _commit_isolated_paths(root, touched, msg, push=push)
    except Exception:
        _restore_files(backups)
        raise

    return {
        "superseded": old_id,
        "by": new_id,
        "path": old_item["path"],
        "commit": commit_sha,
        "pushed": push,
    }


def install_git_hooks(root: pathlib.Path) -> pathlib.Path:
    hooks_dir_raw = subprocess.check_output(
        ["git", "rev-parse", "--git-path", "hooks"], cwd=root, text=True
    ).strip()
    hooks_dir = pathlib.Path(hooks_dir_raw)
    if not hooks_dir.is_absolute():
        hooks_dir = (root / hooks_dir).resolve()
    hooks_dir.mkdir(parents=True, exist_ok=True)

    hook_path = hooks_dir / "pre-commit"
    hook_script = (
        "#!/usr/bin/env sh\n"
        "set -eu\n"
        'export PATH="/opt/homebrew/bin:$HOME/.local/bin:$PATH"\n'
        'REPO_ROOT="$(git rev-parse --show-toplevel)"\n'
        'python3 "$REPO_ROOT/scripts/kb.py" --root "$REPO_ROOT" verify\n'
    )
    hook_path.write_text(hook_script, encoding="utf-8")
    hook_path.chmod(hook_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return hook_path


def install_global_skill(root: pathlib.Path) -> dict[str, str]:
    skill_src = (root / "skills" / "agent-kb").resolve()
    nudge_rule_src = (skill_src / "references" / "global-nudge-rule.md").resolve()
    if not (skill_src / "SKILL.md").exists():
        raise RuntimeError(f"Skill source missing at {skill_src / 'SKILL.md'}")
    if not nudge_rule_src.exists():
        raise RuntimeError(f"Global nudge rule source missing at {nudge_rule_src}")

    home = pathlib.Path.home()
    gemini_cfg_dir = home / ".gemini" / "config"

    # 1. Install native global plugin ~/.gemini/config/plugins/agent-kb
    #    Works across ALL drives (including /Volumes/ds_harness/* outside $HOME!)
    plugin_dir = gemini_cfg_dir / "plugins" / "agent-kb"
    plugin_rules_dir = plugin_dir / "rules"
    plugin_skills_dir = plugin_dir / "skills"
    plugin_rules_dir.mkdir(parents=True, exist_ok=True)
    plugin_skills_dir.mkdir(parents=True, exist_ok=True)

    (plugin_dir / "plugin.json").write_text(
        json.dumps(
            {
                "name": "agent-kb",
                "description": "Slow-Thinking Agent Knowledge Base Curator & Low-Noise Closeout Nudge",
                "repository": "https://github.com/binary-1024/slow-thinking-agent",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    rule_link = plugin_rules_dir / "AGENTS.md"
    if rule_link.is_symlink() or rule_link.exists():
        if not (rule_link.is_symlink() and rule_link.resolve() == nudge_rule_src):
            rule_link.unlink()
            rule_link.symlink_to(nudge_rule_src)
    else:
        rule_link.symlink_to(nudge_rule_src)

    plugin_skill_link = plugin_skills_dir / "agent-kb"
    if plugin_skill_link.is_symlink() or plugin_skill_link.exists():
        if not (plugin_skill_link.is_symlink() and plugin_skill_link.resolve() == skill_src):
            if plugin_skill_link.is_symlink():
                plugin_skill_link.unlink()
            else:
                shutil.rmtree(plugin_skill_link)
            plugin_skill_link.symlink_to(skill_src)
    else:
        plugin_skill_link.symlink_to(skill_src)

    # 2. Maintain ~/.agents/skills/agent-kb symlink for portable CLI resolution
    agents_skills_dir = home / ".agents" / "skills"
    agents_skills_dir.mkdir(parents=True, exist_ok=True)
    symlink_path = agents_skills_dir / "agent-kb"
    if symlink_path.is_symlink():
        if symlink_path.resolve() != skill_src:
            symlink_path.unlink()
            symlink_path.symlink_to(skill_src)
    elif symlink_path.exists():
        if symlink_path.resolve() != skill_src:
            backup = agents_skills_dir / "agent-kb.bak"
            if backup.exists():
                shutil.rmtree(backup)
            symlink_path.rename(backup)
            symlink_path.symlink_to(skill_src)
    else:
        symlink_path.symlink_to(skill_src)

    return {
        "plugin_dir": str(plugin_dir),
        "plugin_rule": str(rule_link),
        "plugin_skill": str(plugin_skill_link),
        "symlink": str(symlink_path),
    }


# ---------------------------------------------------------------------------
# Mount-Safe External Drive (`ds_harness`) Activity Log, Snapshot & Stats
# ---------------------------------------------------------------------------


def resolve_external_kb_dir() -> tuple[pathlib.Path | None, str]:
    """Return (writable_external_dir_or_None, status_reason) without ever creating ghost /Volumes mounts."""
    override = os.environ.get("AGENT_KB_EXTERNAL_DIR", "").strip()
    if override:
        custom_dir = pathlib.Path(override)
        try:
            custom_dir.mkdir(parents=True, exist_ok=True)
            return custom_dir, "mounted_override"
        except OSError as exc:
            return None, f"unavailable ({exc.__class__.__name__})"

    # Strict macOS mount-point guard: NEVER mkdir under /Volumes/ds_harness unless actually mounted!
    if not os.path.ismount(DEFAULT_EXTERNAL_MOUNT):
        return None, "unmounted (/Volumes/ds_harness not attached)"

    ext_dir = DEFAULT_EXTERNAL_MOUNT / EXTERNAL_KB_DIRNAME
    try:
        ext_dir.mkdir(parents=True, exist_ok=True)
        return ext_dir, "mounted (/Volumes/ds_harness/agent-kb)"
    except OSError as exc:
        return None, f"mounted_but_restricted ({exc.__class__.__name__})"


def _fallback_log_path(root: pathlib.Path) -> pathlib.Path:
    git_dir = root / ".git"
    if git_dir.is_dir():
        return git_dir / "kb-activity.fallback.jsonl"
    return root / ".vitepress" / "cache" / "kb-activity.fallback.jsonl"


def _flush_fallback_to_external(fallback: pathlib.Path, ext_log: pathlib.Path) -> int:
    if not fallback.exists():
        return 0
    try:
        pending = fallback.read_text(encoding="utf-8")
        if pending.strip():
            with ext_log.open("a", encoding="utf-8") as fh:
                fh.write(pending if pending.endswith("\n") else pending + "\n")
        fallback.unlink()
        return len([ln for ln in pending.splitlines() if ln.strip()])
    except OSError:
        return 0


def record_activity(
    root: pathlib.Path,
    cmd: str,
    ok: bool,
    duration_ms: float,
    detail: str = "",
) -> None:
    """Non-blocking, fail-open telemetry (~0.2ms append). Never raises or interrupts caller."""
    if os.environ.get("AGENT_KB_DISABLE_TELEMETRY") == "1":
        return
    try:
        try:
            caller_ws = pathlib.Path.cwd().name or "root"
        except OSError:
            caller_ws = "unknown"

        safe_detail = detail[:120]
        if scan_text_for_leaks(safe_detail, "activity"):
            safe_detail = "[redacted]"

        event = {
            "ts": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "cmd": cmd,
            "status": "ok" if ok else "error",
            "workspace": caller_ws,
            "detail": safe_detail,
            "duration_ms": round(duration_ms, 1),
        }
        line = json.dumps(event, ensure_ascii=False) + "\n"

        ext_dir, _ = resolve_external_kb_dir()
        fallback = _fallback_log_path(root)
        if ext_dir is not None:
            ext_log = ext_dir / "activity.jsonl"
            _flush_fallback_to_external(fallback, ext_log)
            with ext_log.open("a", encoding="utf-8") as fh:
                fh.write(line)
            return

        fallback.parent.mkdir(parents=True, exist_ok=True)
        with fallback.open("a", encoding="utf-8") as fh:
            fh.write(line)
    except Exception:
        # Telemetry must NEVER impact any user workflow
        pass


def write_external_snapshot(root: pathlib.Path, max_keep: int = 10) -> dict[str, Any]:
    """Write lightweight (<100KB, <15ms) tar.gz snapshot of KB Markdown & scripts to ds_harness."""
    ext_dir, status = resolve_external_kb_dir()
    if ext_dir is None:
        return {"backed_up": False, "reason": status}

    snap_dir = ext_dir / "snapshots"
    snap_dir.mkdir(parents=True, exist_ok=True)
    today_str = dt.date.today().isoformat()
    dated_snap = snap_dir / f"kb-snapshot-{today_str}.tar.gz"
    latest_snap = snap_dir / "kb-snapshot-latest.tar.gz"
    tmp_snap = snap_dir / f".kb-snapshot-{os.getpid()}.tmp.tar.gz"

    include_roots = (
        "README.md",
        "STATUS.md",
        "AGENTS.md",
        "package.json",
        "00-inbox",
        "01-journeys",
        "02-field-notes",
        "03-knowledge-base",
        "templates",
        "skills",
        "scripts",
        "tests",
        ".vitepress/config.mts",
        ".vitepress/kb-index.json",
    )
    with tarfile.open(tmp_snap, "w:gz") as tf:
        for rel_item in include_roots:
            abs_item = root / rel_item
            if not abs_item.exists():
                continue
            tf.add(
                abs_item,
                arcname=rel_item,
                filter=lambda ti: None if "__pycache__" in ti.name or ti.name.endswith(".pyc") else ti,
            )

    tmp_snap.replace(dated_snap)
    shutil.copy2(dated_snap, latest_snap)

    # Prune old daily snapshots beyond max_keep
    dated_files = sorted(snap_dir.glob("kb-snapshot-????-??-??.tar.gz"))
    for stale in dated_files[:-max_keep]:
        stale.unlink(missing_ok=True)

    return {
        "backed_up": True,
        "snapshot": str(dated_snap),
        "latest": str(latest_snap),
        "size_bytes": dated_snap.stat().st_size,
    }


def get_activity_stats(root: pathlib.Path, limit: int = 15) -> dict[str, Any]:
    ext_dir, storage_status = resolve_external_kb_dir()
    fallback = _fallback_log_path(root)
    flushed = 0
    events: list[dict[str, Any]] = []
    log_file_used = str(fallback)
    log_size_bytes = 0

    if ext_dir is not None:
        ext_log = ext_dir / "activity.jsonl"
        flushed = _flush_fallback_to_external(fallback, ext_log)
        log_file_used = str(ext_log)
        if ext_log.exists():
            log_size_bytes = ext_log.stat().st_size
            for ln in ext_log.read_text(encoding="utf-8").splitlines():
                if ln.strip():
                    try:
                        events.append(json.loads(ln))
                    except json.JSONDecodeError:
                        pass

    if fallback.exists():
        log_size_bytes += fallback.stat().st_size
        for ln in fallback.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                try:
                    events.append(json.loads(ln))
                except json.JSONDecodeError:
                    pass

    by_cmd: dict[str, int] = {}
    by_ws: dict[str, int] = {}
    durations: list[float] = []
    for ev in events:
        c = str(ev.get("cmd", "unknown"))
        w = str(ev.get("workspace", "unknown"))
        by_cmd[c] = by_cmd.get(c, 0) + 1
        by_ws[w] = by_ws.get(w, 0) + 1
        if isinstance(ev.get("duration_ms"), (int, float)):
            durations.append(float(ev["duration_ms"]))

    latest_snap_info: dict[str, Any] | None = None
    if ext_dir is not None:
        latest_snap = ext_dir / "snapshots" / "kb-snapshot-latest.tar.gz"
        if latest_snap.exists():
            st = latest_snap.stat()
            latest_snap_info = {
                "path": str(latest_snap),
                "size_bytes": st.st_size,
                "updated_at": dt.datetime.fromtimestamp(st.st_mtime).astimezone().isoformat(timespec="seconds"),
            }

    return {
        "storage_status": storage_status,
        "log_path": log_file_used,
        "log_size_bytes": log_size_bytes,
        "flushed_fallback_events": flushed,
        "total_triggers": len(events),
        "avg_duration_ms": round(sum(durations) / len(durations), 1) if durations else 0.0,
        "by_command": by_cmd,
        "by_workspace": by_ws,
        "latest_snapshot": latest_snap_info,
        "recent_events": events[-limit:],
    }


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Slow-Thinking Agent Knowledge Base Engine")
    p.add_argument("--root", type=pathlib.Path, default=DEFAULT_ROOT, help="Repository root path")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search existing knowledge base entries")
    p_search.add_argument("query", nargs="?", default="", help="Search keywords (English or Chinese)")
    p_search.add_argument("--type", dest="card_type", help="Filter by card type (e.g. PITFALL, ADR, BP)")
    p_search.add_argument("--limit", type=int, default=8)
    p_search.add_argument("--json", action="store_true", help="Output JSON")

    p_next = sub.add_parser("next-id", help="Print next sequential ID for a card type")
    p_next.add_argument("card_type", help="Card type (SPARK, JOURNEY, WIN, PITFALL, DISCOVERY, ADR, BP, ...)")

    p_ingest = sub.add_parser("ingest", help="Validate, allocate ID, write Markdown, reindex, and verify")
    p_ingest.add_argument("--input", type=pathlib.Path, help="Path to JSON draft payload (omit to read stdin)")
    p_ingest.add_argument("--dry-run", action="store_true", help="Validate and preview without writing")
    p_ingest.add_argument("--commit", action="store_true", help="Create isolated Git commit after verify")
    p_ingest.add_argument("--push", action="store_true", help="Commit and push to upstream")

    p_update = sub.add_parser("update", help="Update status, related links, or sections on an existing card")
    p_update.add_argument("--id", required=True, dest="card_id", help="Existing card ID (e.g. J-001, SPARK-001)")
    p_update.add_argument("--status", help="New status string (e.g. '已沉淀', 'Promoted to J-002')")
    p_update.add_argument("--add-related", default="", help="Comma-separated IDs to link (e.g. 'PIT-002,ADR-002')")
    p_update.add_argument("--input", type=pathlib.Path, help="Optional JSON payload with `sections`/`status`/`add_related`")
    p_update.add_argument("--stdin", action="store_true", help="Read JSON update payload from stdin")
    p_update.add_argument("--commit", action="store_true", help="Create isolated Git commit after verify")
    p_update.add_argument("--push", action="store_true", help="Commit and push to upstream")

    p_sup = sub.add_parser("supersede", help="Mark an older ADR/Journey as Superseded in-place")
    p_sup.add_argument("--id", required=True, dest="old_id", help="Old entry ID (e.g. ADR-001)")
    p_sup.add_argument("--by", required=True, dest="new_id", help="New entry ID (e.g. ADR-002)")
    p_sup.add_argument("--reason", required=True, help="Why the old assumption/decision was superseded")
    p_sup.add_argument("--commit", action="store_true", help="Create isolated Git commit after verify")
    p_sup.add_argument("--push", action="store_true", help="Commit and push to upstream")

    sub.add_parser("reindex", help="Rebuild .vitepress/kb-index.json and README/STATUS auto-index blocks")

    p_verify = sub.add_parser("verify", help="Run all 4 security, leak, schema, and link gates")
    p_verify.add_argument("--check-dist", action="store_true", help="Also verify built .vitepress/dist HTML links")

    p_sync = sub.add_parser("sync", help="Verify clean worktree & all gates, then push commits to origin/main")
    p_sync.add_argument("--remote", default="origin")
    p_sync.add_argument("--branch", default="main")

    p_stats = sub.add_parser("stats", help="Show trigger telemetry and snapshot status on ds_harness")
    p_stats.add_argument("--limit", type=int, default=15, help="Number of recent events to display")
    p_stats.add_argument("--json", action="store_true", help="Output JSON")

    sub.add_parser("backup", help="Write an offline tar.gz snapshot to /Volumes/ds_harness/agent-kb/snapshots")
    sub.add_parser("install-hooks", help="Install local Git pre-commit security & integrity hook")
    sub.add_parser("install-skill", help="Register global agent-kb plugin (skill + low-noise nudge rule)")
    return p


def main(argv: list[str] | None = None) -> int:
    t0 = time.perf_counter()
    args = build_parser().parse_args(argv)
    root = args.root.resolve()
    tracked_cmds = {"search", "ingest", "update", "supersede", "sync", "backup"}
    detail_note = ""

    try:
        if args.cmd == "search":
            hits = search_entries(root, args.query, args.card_type, args.limit)
            detail_note = f"hits={len(hits)}"
            if args.json:
                print(json.dumps(hits, ensure_ascii=False, indent=2))
            elif not hits:
                print("No matching entries found.")
            else:
                for h in hits:
                    print(f"[{h['id']}] ({h['type']} | {h['status']}) {h['title']} -> {h['path']}")
                    if h["snippet"]:
                        print(f"    {h['snippet']}")
            record_activity(root, "search", True, (time.perf_counter() - t0) * 1000, detail_note)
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
            detail_note = f"id={result['id']} type={result['type']}"
            if not args.dry_run:
                try:
                    write_external_snapshot(root)
                except OSError:
                    pass
            record_activity(root, "ingest", True, (time.perf_counter() - t0) * 1000, detail_note)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "update":
            payload_u: dict[str, Any] = {}
            if args.input:
                payload_u = json.loads(args.input.read_text(encoding="utf-8"))
            elif args.stdin:
                payload_u = json.loads(sys.stdin.read())
            if args.status:
                payload_u["status"] = args.status
            if args.add_related:
                extra = [x.strip() for x in args.add_related.split(",") if x.strip()]
                payload_u["add_related"] = list(payload_u.get("add_related", [])) + extra
            res = update_entry(
                root,
                args.card_id,
                payload_u,
                commit=args.commit,
                push=args.push,
            )
            detail_note = f"id={res['updated']} status={res['status']}"
            try:
                write_external_snapshot(root)
            except OSError:
                pass
            record_activity(root, "update", True, (time.perf_counter() - t0) * 1000, detail_note)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "supersede":
            res = supersede_entry(
                root,
                args.old_id,
                args.new_id,
                args.reason,
                commit=args.commit,
                push=args.push,
            )
            detail_note = f"{args.old_id}->Superseded by {args.new_id}"
            try:
                write_external_snapshot(root)
            except OSError:
                pass
            record_activity(root, "supersede", True, (time.perf_counter() - t0) * 1000, detail_note)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "reindex":
            summary = reindex_repo(root)
            print(f"Reindexed {summary['total_entries']} entries -> .vitepress/kb-index.json")
            return 0

        if args.cmd == "verify":
            ok, errs = verify_repo(root, check_dist=args.check_dist)
            if ok:
                entries_count = len(load_all_entries(root))
                dist_note = " + built HTML links" if args.check_dist else ""
                print(
                    f"[OK] Verified {entries_count} KB entries, GitHub Actions SHA/permissions security, secret-leak scan, index freshness, and Markdown{dist_note}."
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
            cur_branch = subprocess.check_output(
                ["git", "symbolic-ref", "--short", "HEAD"], cwd=root, text=True
            ).strip()
            if cur_branch != args.branch:
                print(
                    f"[FAIL] Cannot sync: current branch is `{cur_branch}` (expected `{args.branch}`).",
                    file=sys.stderr,
                )
                return 1
            dirty = subprocess.check_output(
                ["git", "status", "--porcelain"], cwd=root, text=True
            ).strip()
            if dirty:
                print(
                    "[FAIL] Uncommitted changes exist in knowledge base; commit them first so nothing is silently skipped:\n"
                    + dirty,
                    file=sys.stderr,
                )
                return 1
            subprocess.run(["git", "push", args.remote, args.branch], cwd=root, check=True)
            try:
                write_external_snapshot(root)
            except OSError:
                pass
            record_activity(
                root, "sync", True, (time.perf_counter() - t0) * 1000, f"{args.remote}/{args.branch}"
            )
            print(f"[OK] Pushed verified commits to {args.remote}/{args.branch}.")
            return 0

        if args.cmd == "stats":
            st = get_activity_stats(root, limit=args.limit)
            if args.json:
                print(json.dumps(st, ensure_ascii=False, indent=2))
            else:
                print(f"=== Agent-KB Activity & External Storage ({st['storage_status']}) ===")
                print(f"Log Path      : {st['log_path']} ({st['log_size_bytes']} bytes)")
                if st["latest_snapshot"]:
                    snap = st["latest_snapshot"]
                    print(f"Latest Backup : {snap['path']} ({snap['size_bytes']} bytes @ {snap['updated_at']})")
                else:
                    print("Latest Backup : (none yet — run `python3 scripts/kb.py backup`)")
                print(f"Total Triggers: {st['total_triggers']} (avg {st['avg_duration_ms']} ms/call)")
                if st["by_command"]:
                    print(f"By Command    : {st['by_command']}")
                if st["by_workspace"]:
                    print(f"By Workspace  : {st['by_workspace']}")
                if st["recent_events"]:
                    print("\nRecent Events:")
                    for ev in st["recent_events"]:
                        print(
                            f"  - {ev.get('ts')} | {ev.get('cmd'):<9} | ws={ev.get('workspace')} | {ev.get('detail')} ({ev.get('duration_ms')} ms)"
                        )
            return 0

        if args.cmd == "backup":
            snap_res = write_external_snapshot(root)
            record_activity(
                root,
                "backup",
                bool(snap_res.get("backed_up")),
                (time.perf_counter() - t0) * 1000,
                f"backed_up={snap_res.get('backed_up')}",
            )
            print(json.dumps(snap_res, ensure_ascii=False, indent=2))
            return 0 if snap_res.get("backed_up") else 1

        if args.cmd == "install-hooks":
            hp = install_git_hooks(root)
            print(f"[OK] Installed pre-commit hook at {hp}")
            return 0

        if args.cmd == "install-skill":
            info = install_global_skill(root)
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0

    except Exception as exc:
        if args.cmd in tracked_cmds:
            record_activity(root, args.cmd, False, (time.perf_counter() - t0) * 1000, exc.__class__.__name__)
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

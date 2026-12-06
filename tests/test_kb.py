import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from unittest import mock
import unittest

SCRIPT_PATH = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "kb.py"
spec = importlib.util.spec_from_file_location("kb_engine", SCRIPT_PATH)
assert spec and spec.loader
kb = importlib.util.module_from_spec(spec)
sys.modules["kb_engine"] = kb
spec.loader.exec_module(kb)


def _init_temp_kb(root: pathlib.Path) -> None:
    (root / ".github" / "workflows").mkdir(parents=True)
    sha_checkout = "3d3c42e5aac5ba805825da76410c181273ba90b1"
    (root / ".github" / "workflows" / "ci.yml").write_text(
        f"""name: CI
on: [push]
permissions: {{}}
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@{sha_checkout} # v7.0.1
        with:
          persist-credentials: false
      - run: python3 scripts/kb.py verify
""",
        encoding="utf-8",
    )
    for card_spec in kb.CARD_SPECS.values():
        d = root / card_spec.rel_dir
        d.mkdir(parents=True, exist_ok=True)
        (d / "README.md").write_text(
            f"# {card_spec.type_name}\n\n{kb.AUTO_INDEX_START}\nplaceholder\n{kb.AUTO_INDEX_END}\n",
            encoding="utf-8",
        )
    (root / "STATUS.md").write_text(
        f"# STATUS\n\n{kb.AUTO_INDEX_START}\nplaceholder\n{kb.AUTO_INDEX_END}\n",
        encoding="utf-8",
    )


class TestKnowledgeBaseEngine(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_disable_tel = os.environ.get("AGENT_KB_DISABLE_TELEMETRY")
        os.environ["AGENT_KB_DISABLE_TELEMETRY"] = "1"

    def tearDown(self) -> None:
        if self._orig_disable_tel is None:
            os.environ.pop("AGENT_KB_DISABLE_TELEMETRY", None)
        else:
            os.environ["AGENT_KB_DISABLE_TELEMETRY"] = self._orig_disable_tel
    def test_workflow_security_gate_accepts_hardened_and_rejects_weak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_temp_kb(root)
            self.assertEqual(kb.check_github_workflows(root), [])

            # Test all 6 bypass vectors:
            # 1) `run: | # comment` trailing comment + expression injection
            # 2) plain multiline `run:\n  pnpm install`
            # 3) 4-space indented job missing timeout-minutes
            # 4) deep-indented checkout missing persist-credentials
            # 5) duplicate/escalated permissions & pull_request_target
            bad_wf = root / ".github" / "workflows" / "bad.yml"
            sha = "3d3c42e5aac5ba805825da76410c181273ba90b1"
            bad_wf.write_text(
                f"""name: Bad
on:
  pull_request_target:
permissions: {{}}
permissions: write-all
jobs:
    four_space_job:
        runs-on: ubuntu-latest
        steps:
            - uses: actions/checkout@{sha}
            - uses: actions/checkout@v4
              with:
                persist-credentials: false
            - run: | # trailing comment
                echo "${{{{ github.event.issue.title }}}}"
            - run:
                pnpm install
""",
                encoding="utf-8",
            )
            errs = kb.check_github_workflows(root)
            joined = "\n".join(errs)
            self.assertIn("40-char lowercase commit SHA", joined)
            self.assertIn("persist-credentials: false", joined)
            self.assertIn("permissions: {}", joined)
            self.assertIn("Excessive permission", joined)
            self.assertIn("High-risk trigger", joined)
            self.assertIn("timeout-minutes", joined)
            self.assertIn("interpolation inside `run:`", joined)
            self.assertIn("npm ci --ignore-scripts", joined)

    def test_sensitive_leak_gate_blocks_tokens_ips_and_host_paths(self) -> None:
        fake_gh_token = "ghp_" + ("A1b2" * 9)
        fake_sk = "sk-" + ("Z9y8" * 7)
        fake_hf = "hf_" + ("mN3p" * 8)
        fake_jwt = ".".join(["eyJ" + ("aB1c" * 4), "eyJ" + ("dE2f" * 4), "gH3i" * 6])
        fake_db = "postgresql" + "://admin:s3cr3t@" + "db.internal:5432/app"
        fake_hook = "https://open.feishu.cn/" + "open-apis/bot/v2/hook/" + ("9a8b" * 6)
        fake_ip = ".".join(["192", "168", "10", "42"])
        fake_home_eol = "/" + "Users" + "/alice"

        sample = "\n".join(
            [fake_gh_token, fake_sk, fake_hf, fake_jwt, fake_db, fake_hook, fake_ip, fake_home_eol]
        )
        findings = kb.scan_text_for_leaks(sample, "draft.md")
        self.assertEqual(len(findings), 8)

    def test_frontmatter_crlf_quotes_multiline_and_extra_keys(self) -> None:
        raw = (
            '---\r\nid: "PIT-009"\r\ndescription: >-\r\n  multi line\r\n  folded text\r\n'
            "tags: ['a, b', 'c']\r\ncustom_flag: \"keep-me\"\r\n---\r\n# Body\r\n"
        )
        meta, body, start_line = kb.parse_frontmatter_with_offset(raw)
        assert meta is not None
        self.assertEqual(meta["id"], "PIT-009")
        self.assertEqual(meta["description"], "multi line folded text")
        self.assertEqual(meta["tags"], ["a, b", "c"])
        self.assertEqual(meta["custom_flag"], "keep-me")
        self.assertEqual(start_line, 9)
        self.assertEqual(body, "# Body\n")

        dumped = kb.dump_frontmatter(meta)
        meta2, _ = kb.parse_frontmatter(dumped)
        assert meta2 is not None
        self.assertEqual(meta2["custom_flag"], "keep-me")
        self.assertEqual(meta2["tags"], ["a, b", "c"])

    def test_ingest_reindex_search_supersede_and_atomic_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_temp_kb(root)

            spark = kb.ingest_entry(
                root,
                {
                    "type": "SPARK",
                    "slug": "context-rot-question",
                    "title": "长对话工具循环为什么会遗忘约束",
                    "sections": {"phenomenon": "第 15 轮后开始重复失败调用。"},
                },
            )
            self.assertEqual(spark["id"], "SPARK-001")

            journey = kb.ingest_entry(
                root,
                {
                    "type": "JOURNEY",
                    "slug": "context-anti-dilution",
                    "title": "长周期工具调用 Agent 的上下文抗稀释推演",
                    "related": ["SPARK-001"],
                    "sections": {
                        "spark": "长链路遗忘目标。",
                        "scenario": "20 步排障任务。",
                        "architecture": "对比定期摘要与落盘指针。",
                        "engineering": "工具输出门控与置顶锚点。",
                        "decision": "采用双层上下文。",
                    },
                },
            )
            self.assertEqual(journey["id"], "J-001")

            # Add SCENARIO card and verify 10-type count invariant in STATUS.md
            scen = kb.ingest_entry(
                root,
                {
                    "type": "SCENARIO",
                    "slug": "autonomous-debugging",
                    "title": "自主排障 Agent 场景边界",
                    "sections": {
                        "characteristics": "环境反馈驱动。",
                        "boundaries": "高危写操作需人工审批。",
                    },
                },
            )
            self.assertEqual(scen["id"], "SCEN-001")

            adr1 = kb.ingest_entry(
                root,
                {
                    "type": "ADR",
                    "slug": "initial-context-strategy",
                    "title": "采用定期摘要压缩长对话",
                    "domains": ["Context 工程"],
                    "tags": ["context", "summarization"],
                    "sections": {
                        "context": "长链路上下文膨胀。",
                        "options": "| 方案 | 结论 |\n| :--- | :--- |\n| 摘要 | 先试 |",
                        "decision": "先用定期摘要。",
                        "consequences": "省 Token 但有细节损耗。",
                        "revisit": "一旦丢失精确行号则推翻。",
                    },
                },
            )
            self.assertEqual(adr1["id"], "ADR-001")

            pit1 = kb.ingest_entry(
                root,
                {
                    "type": "PITFALL",
                    "slug": "summary-drops-line-numbers",
                    "title": "全量摘要洗丢报错精确行号导致工具幻觉重试",
                    "domains": ["Context 工程"],
                    "tags": ["summarization", "hallucination"],
                    "related": ["ADR-001", "J-001"],
                    "sections": {
                        "what_happened": "第 15 轮摘要后丢失了精确行号。",
                        "root_cause": "有损压缩破坏了高熵标识符。",
                        "solution": "改为落盘指针加状态锚点。",
                        "verification": "准确率从 60% 提升至 95%。",
                    },
                },
            )
            self.assertEqual(pit1["id"], "PIT-001")

            # Close out J-001 and promote SPARK-001 via `update_entry`
            kb.update_entry(
                root,
                "SPARK-001",
                {"status": "Promoted to J-001", "add_related": ["J-001"]},
            )
            upd_j = kb.update_entry(
                root,
                "J-001",
                {
                    "status": "已沉淀",
                    "add_related": ["PIT-001"],
                    "sections": {"feedback": "实测验证见 PIT-001。"},
                },
            )
            self.assertEqual(upd_j["status"], "已沉淀")
            self.assertIn("Step 6", (root / upd_j["path"]).read_text(encoding="utf-8"))

            adr2 = kb.ingest_entry(
                root,
                {
                    "type": "ADR",
                    "slug": "pointer-based-tool-output",
                    "title": "采用落盘引用替代全量有损摘要",
                    "domains": ["Context 工程"],
                    "tags": ["context", "aci"],
                    "related": ["PIT-001"],
                    "sections": {
                        "context": "需要兼顾高信噪比与精确回查。",
                        "options": "全量摘要 vs 落盘指针。",
                        "decision": "切换至落盘指针策略。",
                        "consequences": "工具层增加截断中间件。",
                        "revisit": "模型无损窗口成本降低十倍时重审。",
                    },
                },
            )
            self.assertEqual(adr2["id"], "ADR-002")

            # Reject self-supersede
            with self.assertRaises(ValueError):
                kb.supersede_entry(root, "ADR-001", "ADR-001", "不可自引用")

            # Idempotent supersede (running twice must not duplicate evolution banner)
            kb.supersede_entry(root, "ADR-001", "ADR-002", "实测丢失行号")
            kb.supersede_entry(root, "ADR-001", "ADR-002", "实测丢失行号（更新措辞）")
            adr1_text = (
                root / "03-knowledge-base" / "04-decisions" / "ADR-001-initial-context-strategy.md"
            ).read_text(encoding="utf-8")
            self.assertEqual(adr1_text.count("认知演进说明"), 1)

            # Verify natural Chinese phrase search ("上下文稀释" & "工具重试")
            cjk_hits = kb.search_entries(root, "上下文稀释")
            self.assertGreaterEqual(len(cjk_hits), 1)
            self.assertEqual(cjk_hits[0]["id"], "J-001")

            retry_hits = kb.search_entries(root, "工具重试")
            self.assertGreaterEqual(len(retry_hits), 1)
            self.assertEqual(retry_hits[0]["id"], "PIT-001")

            # Verify bidirectional backlinks in kb-index.json & 10-type count sum in STATUS.md
            idx_data = json.loads((root / ".vitepress" / "kb-index.json").read_text(encoding="utf-8"))
            by_id = {e["id"]: e for e in idx_data["entries"]}
            self.assertIn("PIT-001", by_id["ADR-001"]["backlinks"])
            status_text = (root / "STATUS.md").read_text(encoding="utf-8")
            counts_in_summary = [int(n) for n in re.findall(r"`(\d+)`", status_text.splitlines()[3])]
            self.assertEqual(sum(counts_in_summary), idx_data["total_entries"])

            # Path traversal ID & pre-existing file protection
            with self.assertRaises(ValueError):
                kb.ingest_entry(
                    root,
                    {
                        "id": "../README",
                        "type": "WIN",
                        "slug": "bad-id",
                        "title": "非法 ID",
                        "sections": {
                            "what_happened": "a",
                            "root_cause": "b",
                            "solution": "c",
                            "verification": "d",
                        },
                    },
                )

            # Atomic fail-closed check on leaked secret
            leaked_token = "ghp_" + ("k" * 36)
            with self.assertRaises(ValueError):
                kb.ingest_entry(
                    root,
                    {
                        "type": "WIN",
                        "slug": "leaked-win",
                        "title": "包含敏感凭据的错误草稿",
                        "sections": {
                            "what_happened": f"Token: {leaked_token}",
                            "root_cause": "测试脱敏拦截",
                            "solution": "剥离凭据",
                            "verification": "门禁拦截成功",
                        },
                    },
                )
            self.assertEqual(list((root / "02-field-notes" / "wins").glob("WIN-*.md")), [])
            ok, errs = kb.verify_repo(root)
            self.assertTrue(ok, errs)

    def test_gate3_and_gate4_markdown_fences_tags_and_stale_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_temp_kb(root)
            kb.ingest_entry(
                root,
                {
                    "type": "SPARK",
                    "slug": "fence-test",
                    "title": "测试多层围栏与双反引号",
                    "body_markdown": (
                        "## 原始现象与直觉疑问\n\n"
                        "双反引号包裹模板语法 `` `{{safe_var}}` `` 与 `` `<tool_call>` `` 不应报错。\n\n"
                        "````markdown\n"
                        "```yaml\n"
                        "raw_inside_4_backticks: {{ignored}}\n"
                        "<unclosed_inside_fence>\n"
                        "```\n"
                        "````\n"
                    ),
                },
            )
            ok, errs = kb.verify_repo(root)
            self.assertTrue(ok, errs)

            # Introduce bare custom XML tag, bare {{ }}, and directory link without /README.md
            bad_doc = root / "README.md"
            bad_doc.write_text(
                "# Bad\n\nBare <tool_call> and {{raw_mustache}} and [dir](./00-inbox)\n",
                encoding="utf-8",
            )
            ok2, errs2 = kb.verify_repo(root)
            self.assertFalse(ok2)
            joined = "\n".join(errs2)
            self.assertIn("<tool_call>", joined)
            self.assertIn("Bare `{{ ... }}`", joined)
            self.assertIn("points to a directory", joined)

    def test_git_isolated_commit_preserves_unrelated_staged_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_temp_kb(root)
            subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
            subprocess.run(["git", "add", "-A"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, stdout=subprocess.DEVNULL)

            # Stage an unrelated file in git index BEFORE calling ingest_entry(commit=True)
            (root / "unrelated.txt").write_text("work in progress\n", encoding="utf-8")
            subprocess.run(["git", "add", "unrelated.txt"], cwd=root, check=True)

            res = kb.ingest_entry(
                root,
                {
                    "type": "SPARK",
                    "slug": "isolated-commit",
                    "title": "验证暂存区隔离提交",
                    "sections": {"phenomenon": "不会误把 unrelated.txt 提交进去。"},
                },
                commit=True,
            )
            self.assertIsNotNone(res["commit"])

            committed_files = subprocess.check_output(
                ["git", "show", "--name-only", "--pretty=format:", "HEAD"],
                cwd=root,
                text=True,
            ).splitlines()
            self.assertNotIn("unrelated.txt", committed_files)

            # `sync` must fail closed while `unrelated.txt` is still uncommitted
            rc = kb.main(["--root", str(root), "sync"])
            self.assertEqual(rc, 1)

    def test_live_repository_and_all_templates_pass_verification(self) -> None:
        # 1. Verify the real repository on disk passes all 4 gates + index freshness
        ok, errs = kb.verify_repo(kb.DEFAULT_ROOT)
        self.assertTrue(ok, errs)

        # 2. Verify all 8 templates in templates/*.md satisfy Gate 3 & Gate 4 out of the box
        template_targets = [
            ("spark.md", "00-inbox/SPARK-001-sample.md", "SPARK-001"),
            ("journey-idea-to-decision.md", "01-journeys/J-001-sample.md", "J-001"),
            ("field-note.md", "02-field-notes/pitfalls/PIT-001-sample.md", "PIT-001"),
            ("scenario.md", "03-knowledge-base/01-scenarios/SCEN-001-sample.md", "SCEN-001"),
            ("architecture.md", "03-knowledge-base/02-architecture/ARCH-001-sample.md", "ARCH-001"),
            ("engineering.md", "03-knowledge-base/03-engineering/ENG-001-sample.md", "ENG-001"),
            ("adr-decision.md", "03-knowledge-base/04-decisions/ADR-001-sample.md", "ADR-001"),
            ("best-practice.md", "03-knowledge-base/05-best-practices/BP-001-sample.md", "BP-001"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_temp_kb(root)
            for tmpl_name, dest_rel, sample_id in template_targets:
                src = kb.DEFAULT_ROOT / "templates" / tmpl_name
                self.assertTrue(src.exists(), f"Missing template {tmpl_name}")
                content = (
                    src.read_text(encoding="utf-8")
                    .replace("SPARK-XXX", sample_id)
                    .replace("J-XXX", sample_id)
                    .replace("PIT-XXX", sample_id)
                    .replace("SCEN-XXX", sample_id)
                    .replace("ARCH-XXX", sample_id)
                    .replace("ENG-XXX", sample_id)
                    .replace("ADR-XXX", sample_id)
                    .replace("BP-XXX", sample_id)
                    .replace("YYYY-MM-DD", "2026-12-05")
                )
                dest = root / dest_rel
                dest.write_text(content, encoding="utf-8")

            kb.reindex_repo(root)
            ok_tmpl, errs_tmpl = kb.verify_repo(root)
            self.assertTrue(ok_tmpl, errs_tmpl)

            # Verify --check-dist handles GitHub Pages project subpath `/slow-thinking-agent/`
            dist = root / ".vitepress" / "dist"
            (dist / "assets").mkdir(parents=True)
            (dist / "assets" / "app.css").write_text("body{}", encoding="utf-8")
            (dist / "index.html").write_text(
                '<a href="/slow-thinking-agent/">Home</a><link href="/slow-thinking-agent/assets/app.css">',
                encoding="utf-8",
            )
            old_ga = os.environ.get("GITHUB_ACTIONS")
            old_repo = os.environ.get("GITHUB_REPOSITORY")
            try:
                os.environ["GITHUB_ACTIONS"] = "true"
                os.environ["GITHUB_REPOSITORY"] = "binary-1024/slow-thinking-agent"
                ok_dist, errs_dist = kb.verify_repo(root, check_dist=True)
                self.assertTrue(ok_dist, errs_dist)
            finally:
                if old_ga is None:
                    os.environ.pop("GITHUB_ACTIONS", None)
                else:
                    os.environ["GITHUB_ACTIONS"] = old_ga
                if old_repo is None:
                    os.environ.pop("GITHUB_REPOSITORY", None)
                else:
                    os.environ["GITHUB_REPOSITORY"] = old_repo

    def test_external_drive_mount_guard_fallback_flush_and_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "repo"
            ext_sim = pathlib.Path(tmp) / "ds_harness_sim"
            root.mkdir()
            (root / ".git").mkdir()
            _init_temp_kb(root)
            (root / "README.md").write_text("# KB\n", encoding="utf-8")

            os.environ["AGENT_KB_DISABLE_TELEMETRY"] = "0"
            old_ext = os.environ.get("AGENT_KB_EXTERNAL_DIR")
            try:
                # 1. Unmounted external drive: must NEVER mkdir /Volumes/ds_harness, buffers in .git/
                os.environ.pop("AGENT_KB_EXTERNAL_DIR", None)
                with mock.patch("os.path.ismount", return_value=False):
                    kb.record_activity(root, "search", True, 12.4, "hits=3")
                    snap_res = kb.write_external_snapshot(root)
                    self.assertFalse(snap_res["backed_up"])
                fallback = root / ".git" / "kb-activity.fallback.jsonl"
                self.assertTrue(fallback.exists())

                # 2. Drive re-attached: flushes fallback into external activity.jsonl & creates tar.gz backup
                os.environ["AGENT_KB_EXTERNAL_DIR"] = str(ext_sim)
                kb.record_activity(root, "ingest", True, 28.6, "id=PIT-001")
                self.assertFalse(fallback.exists())
                self.assertTrue((ext_sim / "activity.jsonl").exists())

                snap_ok = kb.write_external_snapshot(root)
                self.assertTrue(snap_ok["backed_up"])
                self.assertTrue((ext_sim / "snapshots" / "kb-snapshot-latest.tar.gz").exists())

                stats = kb.get_activity_stats(root)
                self.assertEqual(stats["total_triggers"], 2)
                self.assertEqual(stats["by_command"], {"search": 1, "ingest": 1})
                self.assertIsNotNone(stats["latest_snapshot"])
            finally:
                if old_ext is None:
                    os.environ.pop("AGENT_KB_EXTERNAL_DIR", None)
                else:
                    os.environ["AGENT_KB_EXTERNAL_DIR"] = old_ext


if __name__ == "__main__":
    unittest.main()

import importlib.util
import pathlib
import sys
import tempfile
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
    def test_workflow_security_gate_accepts_hardened_and_rejects_weak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_temp_kb(root)
            self.assertEqual(kb.check_github_workflows(root), [])

            # Unpinned tag, missing top-level permissions, missing persist-credentials,
            # missing timeout-minutes, expression injection, and npm install
            bad_wf = root / ".github" / "workflows" / "bad.yml"
            bad_wf.write_text(
                """name: Bad
on: [push]
jobs:
  insecure:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          echo "${{ github.event.head_commit.message }}"
          npm install
""",
                encoding="utf-8",
            )
            errs = kb.check_github_workflows(root)
            joined = "\n".join(errs)
            self.assertIn("40-char lowercase commit SHA", joined)
            self.assertIn("persist-credentials: false", joined)
            self.assertIn("permissions: {}", joined)
            self.assertIn("timeout-minutes", joined)
            self.assertIn("interpolation inside `run:`", joined)
            self.assertIn("npm ci --ignore-scripts", joined)

    def test_sensitive_leak_gate_blocks_tokens_ips_and_host_paths(self) -> None:
        fake_gh_token = "ghp_" + ("A1b2" * 9)
        fake_sk = "sk-" + ("Z9y8" * 7)
        fake_ip = ".".join(["192", "168", "10", "42"])
        fake_home = "/" + "Users" + "/alice/secret-repo/app.py"

        sample = "\n".join([fake_gh_token, fake_sk, fake_ip, fake_home])
        findings = kb.scan_text_for_leaks(sample, "draft.md")
        self.assertEqual(len(findings), 4)

    def test_ingest_reindex_search_supersede_and_atomic_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _init_temp_kb(root)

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
                        "options": "1. 全量保留；2. 定期摘要。",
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
                    "title": "全量摘要洗丢报错精确行号导致修复偏航",
                    "domains": ["Context 工程"],
                    "tags": ["summarization", "hallucination"],
                    "related": ["ADR-001"],
                    "sections": {
                        "what_happened": "第 15 轮摘要后丢失了精确行号。",
                        "root_cause": "有损压缩破坏了高熵标识符。",
                        "solution": "改为落盘指针加状态锚点。",
                        "verification": "准确率从 60% 提升至 95%。",
                    },
                },
            )
            self.assertEqual(pit1["id"], "PIT-001")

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

            sup = kb.supersede_entry(
                root, "ADR-001", "ADR-002", "实测有损摘要丢失行号（见 PIT-001）"
            )
            self.assertEqual(sup["superseded"], "ADR-001")

            hits = kb.search_entries(root, "summarization")
            self.assertGreaterEqual(len(hits), 2)

            # Atomic fail-closed check: leaked token must be rejected without writing file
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


if __name__ == "__main__":
    unittest.main()

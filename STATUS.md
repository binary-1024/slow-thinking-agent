# 思考与知识沉淀看板 (`STATUS.md`)

> 记录当前知识库的实时资产全景、待攻关思考命题以及认知底座的演进记录。

---

## 1. 当前仓库基线

- **仓库阶段**：`v0.3` 全闭环加固版（双轴 Markdown + `scripts/kb.py` 中英检索/原子入库/状态演进/双向反向链接引擎 + 四层安全脱敏与构建产物死链门禁 + 零漏洞锁定依赖 + 全局跨项目 `agent-kb` Skill）
- **线上站点**：https://binary-1024.github.io/slow-thinking-agent/
- **远端仓库**：https://github.com/binary-1024/slow-thinking-agent

---

## 2. 知识库实时全景与最近沉淀（由 `kb.py reindex` 自动维护）

<!-- KB-AUTO-INDEX:START -->
- **当前沉淀总量**：共 **13** 篇（💡 闪念 `1` · 🧭 推演 `1` · ✅ 好经验 `1` · 🪤 踩坑 `5` · 🔭 新发现 `0` · 🎯 场景 `0` · 🏗️ 架构 `0` · ⚙️ 工程 `0` · ⚖️ 决策 `3` · 🏆 最佳实践 `2`）

| 编号 | 类型 | 标题 | 状态 | 更新日期 |
| :--- | :--- | :--- | :--- | :--- |
| [PIT-005](./02-field-notes/pitfalls/PIT-005-mid-session-skill-pivot-blindspot-and-metric-report-drift.md) | `PITFALL` | 长会话跨阶段转场漏挂载根因技能与评测报表「展示态尾差 + 极性标签后缀碰撞」陷阱 | `Verified` | 2026-12-11 |
| [PIT-004](./02-field-notes/pitfalls/PIT-004-cross-layer-dialect-antinomy-and-heuristic-hard-gate-traps.md) | `PITFALL` | 证据锁定型 Agent 跨层演进中的「探针合成注释与去注释防伪门禁互锁 + 低熵启发式越权硬拦」陷阱 | `Verified` | 2026-12-09 |
| [ADR-003](./03-knowledge-base/04-decisions/ADR-003-asymmetric-witness-vs-universal-cutset-gate-for-negative-verdict.md) | `ADR` | 采用「零轮次组件耦合割集 + 机械支配防伪 + 完备度门控导出」消解验证类 Agent 的假阴性与未决雪崩悖论 | `Accepted` | 2026-12-09 |
| [PIT-003](./02-field-notes/pitfalls/PIT-003-portable-skill-host-leak-and-monorepo-calibration.md) | `PITFALL` | 跨宿主便携 Skill 落地大型仓库时的「家目录沙盒越界崩溃 + 归档与机器契约雪崩误报」陷阱 | `Verified` | 2026-12-06 |
| [WIN-001](./02-field-notes/wins/WIN-001-cartographer-plus-paired-audit-uncovers-stateful-bugs.md) | `WIN` | 「确定性拓扑热点测绘 + 结对反事实精读」在 13 万行高覆盖仓库中精准捕获跨请求与恢复状态机 P0 缺陷 | `Verified` | 2026-12-06 |
| [PIT-002](./02-field-notes/pitfalls/PIT-002-vitepress-inline-code-vue-mustache-collision.md) | `PITFALL` | VitePress 将行内代码中的双花括号模板误解析为 Vue 表达式导致构建崩溃 | `Verified` | 2026-12-05 |
| [BP-002](./03-knowledge-base/05-best-practices/BP-002-github-actions-supply-chain-hardening.md) | `BP` | GitHub Actions 供应链与自动化流水线安全基线准则 | `实战反复验证` | 2026-12-05 |
| [ADR-002](./03-knowledge-base/04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md) | `ADR` | 采用「零依赖 CLI 引擎 + 四重安全脱敏门禁 + 预览后推送」支撑跨项目经验沉淀 | `Accepted` | 2026-12-05 |
| [SPARK-001](./00-inbox/SPARK-001-context-rot-in-long-loops.md) | `SPARK` | 为什么 Agent 调了十几次工具后开始胡言乱语、忘记最初目标？ | `Promoted to J-001` | 2026-12-05 |
| [PIT-001](./02-field-notes/pitfalls/PIT-001-raw-tool-output-bloats-context.md) | `PITFALL` | 全量保留原始 Tool JSON 输出导致注意力塌缩与幻觉重试 | `Verified` | 2026-12-05 |
| [J-001](./01-journeys/J-001-long-horizon-context-snr.md) | `JOURNEY` | 长周期工具调用 Agent 的上下文抗稀释推演 | `已沉淀` | 2026-12-05 |
| [BP-001](./03-knowledge-base/05-best-practices/BP-001-aci-tool-output-snr.md) | `BP` | ACI（Agent-Computer Interface）工具返回值与报错信息的信噪比设计准则 | `实战反复验证` | 2026-12-05 |
<!-- KB-AUTO-INDEX:END -->

---

## 3. 待探索主题池（Backlog）

- `【待补】` **场景边界（`SCENARIO`）**：什么任务适合 Single-Agent Loop，什么任务必须拆分为确定性 Workflow 或 Multi-Agent？
- `【待补】` **工程化（`ENG`）**：Agent 评估体系（Eval）如何从 0 到 1 用最小成本冷启动，避免靠“体感调优”？
- `【待补】` **可靠性（`ARCH` / `ENG`）**：工具执行副作用（写库、调外部 API、改文件）的幂等、回滚与人工确认（HITL）分级设计。

---

## 4. 最近沉淀记录（Changelog）

- **2026-12-05 (`v0.3`)**：完成全仓深度复核与加固——修复 VitePress `README.md` 相对链接构建 404 并接入 `--check-dist` 产物链接审计；通过 `overrides` 升级 `vite`/`esbuild` 实现 `npm audit` 零漏洞；新增中文 CJK 双字分词检索、`kb.py update` 演进结案子命令、双向反向链接自动聚合与全套 8 类标准模板。
- **2026-12-05 (`v0.2`)**：实施 GitHub Actions 40 位 Commit SHA 锁定与最小权限隔离，开发 `scripts/kb.py` 四重安全脱敏门禁与跨项目全局 `agent-kb` Skill，沉淀 `BP-002`、`ADR-002`、`PIT-002`。
- **2026-12-05 (`v0.1`)**：初始化双轴知识库骨架并建立 `SPARK-001 -> J-001 -> PIT-001 -> ADR-001 -> BP-001` 贯通示例，上线 GitHub Pages。

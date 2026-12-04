# 慢慢思考：Agent 开发与设计知识库

> **从一个念头、一个需求点出发，完整留存「如何一步步做出决策与思考」的推演脉络，并将实战中的好经验、血泪坑与新发现沉淀为可复用的 Agent 工程体系。**
>
> 🌐 **线上知识库网站**：https://binary-1024.github.io/slow-thinking-agent/ · 📦 **GitHub 仓库**：https://github.com/binary-1024/slow-thinking-agent

---

## 一、为什么采用「双轴演进」结构？

很多技术笔记写着写着就停更，通常死于两个极端：
- **纯静态分类目录**：一开始就分好架构、工程、最佳实践，但真实开发里一个突发念头或一次线上翻车往往横跨多层，拆散存放直接割裂了**「当时为什么这么想、怎么一步步拍板」**的上下文。
- **纯时间流水账**：随手记了几十篇日常复盘，半年后想查“Tool 接口怎么设计防呆”或“长链路上下文怎么防稀释”，根本翻不出来。

因此本仓库采用 **「纵向追踪决策演进 × 横向沉淀结构化知识」** 的双轴模型，并配以确定性 CLI 引擎自动维护双向知识图谱：

```text
  [日常输入]                   [纵向：动态思考与验证流]                       [横向：体系化知识库沉淀]

 💡 模糊念头/痛点 ──► 00-inbox (SPARK 闪念捕手)
                         │
                         ▼ (值得深入推演：kb.py ingest / update)
                    01-journeys (J 全链路推演录：念头→场景→架构→工程化落地→拍板→反馈)
                         │                                           ┌──► 01-scenarios (SCEN 场景拆解与边界)
                         ▼ (动手验证 & 真实反馈)                        ├──► 02-architecture (ARCH 认知与控制流架构)
                    02-field-notes (实战经验池) ◄──── 自动双向反向链接 ──┼──► 03-engineering (ENG Context/Tool/Eval 工程化)
                      ├── wins/        (✅ WIN 好经验)                ├──► 04-decisions (ADR 关键决策与权衡)
                      ├── pitfalls/    (🪤 PIT 踩坑实录)              └──► 05-best-practices (BP 🏆 最佳实践与反模式)
                      └── discoveries/ (🔭 DISC 新发现)
```

---

## 二、全局目录导航

| 模块 | 定位 | 入口 | 何时写入？ |
| :--- | :--- | :--- | :--- |
| **00-inbox** | 💡 闪念捕手 | [进入闪念池](./00-inbox/README.md) | 散步/调代码突然冒出一句疑问或直觉，用 `agent-kb` 一句话生成 `SPARK` 卡片留档 |
| **01-journeys** | 🧭 全链路推演录 | [进入推演录](./01-journeys/README.md) | 拿到具体需求点或复杂命题时，按 6 步法从念头推演到决策，实测后用 `kb.py update` 回填结案 |
| **02-field-notes** | 🧪 实战经验池 | [进入经验池](./02-field-notes/README.md) | 实测跑通的巧思（`wins`）、翻车现场（`pitfalls`）、模型能力新观察（`discoveries`） |
| **03-knowledge-base** | 📚 结构化知识库 | [进入知识库](./03-knowledge-base/README.md) | 经过实战检验后，沉淀跨项目复用的场景、架构、工程专题、ADR 决策与最佳实践 |
| **templates** | 🛠️ 慢思考模板 | [查看模板集](./templates/README.md) | 覆盖全部 10 类知识卡的 8 套标准 Frontmatter 提问式脚手架 |
| **STATUS.md** | 📌 思考看板 | [查看当前状态](./STATUS.md) | 查看全库实时统计全景、最近沉淀动态与待探索主题池 |

---

## 三、端到端贯通示范与工程自举沉淀（开箱即读）

### 1. 「从一句闪念到最佳实践」5 步贯通链路
1. **起点念头**：[SPARK-001：为什么 Agent 调了十几次工具后开始胡言乱语、忘记最初目标？](./00-inbox/SPARK-001-context-rot-in-long-loops.md)
2. **全链路推演**：[J-001：长周期工具调用 Agent 的上下文抗稀释推演](./01-journeys/J-001-long-horizon-context-snr.md)
3. **实战踩坑复盘**：[PIT-001：全量保留原始 Tool JSON 输出导致注意力塌缩与幻觉重试](./02-field-notes/pitfalls/PIT-001-raw-tool-output-bloats-context.md)
4. **架构与工程决策**：[ADR-001：采用「工作记忆摘要锚点 + 大体积工具输出落盘引用」双层上下文策略](./03-knowledge-base/04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md)
5. **沉淀最佳实践**：[BP-001：ACI（Agent-Computer Interface）工具返回值与报错信息的信噪比设计准则](./03-knowledge-base/05-best-practices/BP-001-aci-tool-output-snr.md)

### 2. 本仓库自身工程化沉淀的真实卡片
- 🏆 [BP-002：GitHub Actions 供应链与自动化流水线安全基线准则](./03-knowledge-base/05-best-practices/BP-002-github-actions-supply-chain-hardening.md)
- ⚖️ [ADR-002：采用「零依赖 CLI 引擎 + 四重安全脱敏门禁 + 预览后推送」支撑跨项目经验沉淀](./03-knowledge-base/04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md)
- 🪤 [PIT-002：VitePress 将行内代码中的双花括号模板误解析为 Vue 表达式导致构建崩溃](./02-field-notes/pitfalls/PIT-002-vitepress-inline-code-vue-mustache-collision.md)

---

## 四、跨项目随时沉淀：全局 Skill (`agent-kb`) 与安全门禁引擎

本仓库内置零外部依赖引擎 `scripts/kb.py` 与全局 Skill `skills/agent-kb/`，支持你在**任何其他项目开发过程中**直接对 AI 说：
- *“把这个坑脱敏记到我的 Agent 知识库里”*
- *“先查一下我的 Agent 知识库里有没有关于上下文稀释或工具重试的决策”*
- *“帮我把 J-001 的实战验证结果补齐并结案”*

### 首次在新机器挂载全局 Skill 与本地 Git 安全钩子
```bash
python3 scripts/kb.py install-skill
python3 scripts/kb.py install-hooks
```

### 四重确定性门禁（`python3 scripts/kb.py verify --check-dist`）
每次入库、本地 `git commit`（`pre-commit`）与 GitHub Actions 发布前均强制执行：
1. **GitHub Actions 供应链安全审计**：强制外部 Action 锁定完整 40 位 Commit SHA、顶层 `permissions: {}` 最小权限、`persist-credentials: false`、`npm ci --ignore-scripts`、超时熔断与防脚本注入；
2. **公开仓库防泄密扫描**：自动拦截云/LLM API Key、Token、私钥、JWT、数据库连接串、办公 IM Webhook、内网 IP 与本机用户名路径；
3. **慢思考结构、索引新鲜度与元数据契约校验**：校验 Frontmatter 唯一编号、双向关联引用、索引同步状态与必填思考章节；
4. **全仓 Markdown 死链、Vue 模板冲突与构建产物 HTML 链接完整性检查**。

---

## 五、Git 认知版本化约定

把每一次 Git Commit 当作一次**认知快照**。**核心铁律：当旧决策被后续实践证伪时，使用 `python3 scripts/kb.py supersede --id ADR-xxx --by ADR-yyy --reason "..." --commit` 原地标记为 `Superseded`，保留当时忽略的前提与完整认知演进链，绝不无痕删除历史思考。**

| Commit 前缀 | 含义 | 示例 |
| :--- | :--- | :--- |
| `spark:` | 捕获新念头或待解问题 | `spark(SPARK-002): 记录多 Agent 通信协议损耗过高的疑问` |
| `journey:` | 新增或演进全链路决策推演 | `journey(J-002): 完成代码审查 Agent 的场景边界与架构对比` |
| `win:` | 记录验证有效的正面实践 | `win(WIN-001): 验证错误提示附带修复建议降低 60% 无效重试` |
| `pitfall:` | 记录踩坑现场与根因分析 | `pitfall(PIT-003): 复盘并行子 Agent 共享写目录引发文件覆盖` |
| `discovery:` | 记录模型新特性或反直觉发现 | `discovery(DISC-001): 测出推理模型在超长提示下的指令衰减规律` |
| `decision:` | 新增或演进替代 ADR 决策 | `decision(ADR-003): 用确定性状态机替代纯 Prompt 编排审批流` |
| `distill:` | 提炼沉淀到横向知识库 / 最佳实践 | `distill(BP-003): 沉淀 Agent 评估集冷启动构建手册` |

---

## 六、像网站一样访问（本地预览 & GitHub Pages 自动上线）

### 1. 本地确定性安装与预览
```bash
npm ci --ignore-scripts
npm run docs:dev
```
浏览器打开 `http://localhost:5173`，支持 `Cmd/Ctrl + K` 本地全文检索、深浅色切换与右侧大纲导航。

### 2. 验证并同步发布到线上 GitHub Pages
```bash
npm run docs:build
python3 scripts/kb.py verify --check-dist
python3 scripts/kb.py sync
```
推送到 `main` 后，GitHub Actions 会在通过全套单测与安全门禁后约 30 秒内自动更新 https://binary-1024.github.io/slow-thinking-agent/ 。

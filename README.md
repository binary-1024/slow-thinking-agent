# 慢慢思考：Agent 开发与设计知识库

> **从一个念头、一个需求点出发，完整留存「如何一步步做出决策与思考」的推演脉络，并将实战中的好经验、血泪坑与新发现沉淀为可复用的 Agent 工程体系。**

---

## 一、为什么采用「双轴演进」结构？

很多技术笔记写着写着就停更，通常死于两个极端：
- **纯静态分类目录**：一开始就分好架构、工程、最佳实践，但真实开发里一个突发念头或一次线上翻车往往横跨多层，拆散存放直接割裂了**「当时为什么这么想、怎么一步步拍板」**的上下文。
- **纯时间流水账**：随手记了几十篇日常复盘，半年后想查“Tool 接口怎么设计防呆”或“长链路上下文怎么防稀释”，根本翻不出来。

因此本仓库采用 **「纵向追踪决策演进 × 横向沉淀结构化知识」** 的双轴模型：

```text
  [日常输入]                   [纵向：动态思考与验证流]                       [横向：体系化知识库沉淀]

 💡 模糊念头/痛点 ──► 00-inbox (闪念捕手)
                         │
                         ▼ (值得深入推演)
                    01-journeys (全链路推演录：念头→场景→架构→工程→拍板)
                         │                                           ┌──► 01-scenarios (场景拆解与边界)
                         ▼ (动手验证 & 真实反馈)                        ├──► 02-architecture (认知与控制流架构)
                    02-field-notes (实战经验池) ────── 提炼与双向链接 ───┼──► 03-engineering (Context/Tool/Eval 工程化)
                      ├── wins/        (✅ 好经验)                     ├──► 04-decisions (ADR 关键决策与权衡)
                      ├── pitfalls/    (🪤 踩坑实录)                   └──► 05-best-practices (🏆 最佳实践与反模式)
                      └── discoveries/ (🔭 新发现)
```

---

## 二、全局目录导航

| 模块 | 定位 | 入口 | 何时写入？ |
| :--- | :--- | :--- | :--- |
| **00-inbox** | 💡 闪念捕手 | [进入闪念池](./00-inbox/README.md) | 散步/调代码突然冒出一个念头、一句疑问，30 秒低摩擦记下，不求格式完整 |
| **01-journeys** | 🧭 全链路推演录 | [进入推演录](./01-journeys/README.md) | 拿到一个具体需求点或想清楚一个复杂命题时，按 6 步法从念头一路推演到决策 |
| **02-field-notes** | 🧪 实战经验池 | [进入经验池](./02-field-notes/README.md) | 实测跑通的巧思（`wins`）、翻车现场（`pitfalls`）、模型能力新观察（`discoveries`） |
| **03-knowledge-base** | 📚 结构化知识库 | [进入知识库](./03-knowledge-base/README.md) | 经过实战检验后，沉淀跨项目可复用的场景、架构、工程化、ADR 决策与最佳实践 |
| **templates** | 🛠️ 慢思考模板 | [查看模板集](./templates/README.md) | 新建推演、复盘踩坑、记录 ADR 或提炼最佳实践时直接复制使用 |
| **STATUS.md** | 📌 思考看板 | [查看当前状态](./STATUS.md) | 查看当前正在攻关的命题、待验证假设与近期认知迭代 |

---

## 三、一套迷你贯通示范（开箱即读）

仓库内置了 **1 组端到端串联示例**，直观演示一个朴素念头如何走完闭环（阅读完熟悉套路后可随时保留作参考或替换）：

1. **起点念头**：[SPARK-001：为什么 Agent 调了十几次工具后开始胡言乱语、忘记最初目标？](./00-inbox/SPARK-001-context-rot-in-long-loops.md)
2. **全链路推演**：[J-001：长周期工具调用 Agent 的上下文抗稀释推演](./01-journeys/J-001-long-horizon-context-snr.md)
3. **实战踩坑复盘**：[PIT-001：全量保留原始 Tool JSON 输出导致注意力塌缩与幻觉重试](./02-field-notes/pitfalls/PIT-001-raw-tool-output-bloats-context.md)
4. **架构与工程决策**：[ADR-001：采用「工作记忆摘要锚点 + 大体积工具输出落盘引用」双层上下文策略](./03-knowledge-base/04-decisions/ADR-001-tiered-tool-output-and-state-anchor.md)
5. **沉淀最佳实践**：[BP-001：ACI（Agent-Computer Interface）工具返回值与报错信息的信噪比设计准则](./03-knowledge-base/05-best-practices/BP-001-aci-tool-output-snr.md)

此外还沉淀了围绕本仓库自身工程化的真实决策与安全基线：
- [BP-002：GitHub Actions 供应链与自动化流水线安全基线准则](./03-knowledge-base/05-best-practices/BP-002-github-actions-supply-chain-hardening.md)
- [ADR-002：采用「零依赖 CLI 引擎 + 四重安全脱敏门禁 + 预览后推送」支撑跨项目经验沉淀](./03-knowledge-base/04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md)

---

## 四、跨项目随时沉淀：全局 Skill (`agent-kb`) 与安全门禁引擎

本仓库内置了零外部依赖引擎 `scripts/kb.py` 与全局 Skill `skills/agent-kb/`，支持你在**任何其他项目开发过程中**直接对 AI 说：
- *“把这个坑脱敏记到我的 Agent 知识库里”*
- *“先查一下我的 Agent 知识库里有没有关于 Tool 重试的决策或坑”*
- *“帮我用慢思考推演一下这个需求并沉淀入库”*

### 首次在新机器挂载全局 Skill 与本地 Git 安全钩子
```bash
python3 scripts/kb.py install-skill
python3 scripts/kb.py install-hooks
```

### 四重确定性门禁（`python3 scripts/kb.py verify`）
每次入库、本地 `git commit`（`pre-commit`）与 GitHub Actions 构建前都会自动强制执行：
1. **GitHub Actions 供应链安全审计**：强制所有外部 Action 锁定完整 40 位 Commit SHA、顶层 `permissions: {}` 最小权限、`persist-credentials: false`、`npm ci --ignore-scripts` 与防脚本注入；
2. **公开仓库防泄密扫描**：自动拦截 API Key/Token、私钥、内网 IP 与本机用户名绝对路径，防止从私有项目误带敏感信息上公网；
3. **慢思考结构与元数据契约校验**：校验 Frontmatter 唯一编号、双向关联引用与必填思考维度（拒绝无根因抽象的纯报错流水账）；
4. **全仓死链与 VitePress 编译语法检查**。

---

## 五、Git 认知版本化约定

把每一次 Git Commit 当作一次**认知快照**。**核心铁律：当旧决策被后续实践证伪时，将原文档状态改为 `Superseded（已演进替代）` 并注明当时忽略了什么前提，绝不抹除历史思考过程。**

| Commit 前缀 | 含义 | 示例 |
| :--- | :--- | :--- |
| `spark:` | 捕获新念头或待解问题 | `spark: 记录多 Agent 通信协议损耗过高的直觉疑问` |
| `journey:` | 新增或推进全链路决策推演 | `journey(J-002): 完成代码审查 Agent 的场景边界与架构对比` |
| `win:` | 记录验证有效的正面实践 | `win: 验证错误提示附带修复建议可降低 60% 无效重试` |
| `pitfall:` | 记录踩坑现场与根因分析 | `pitfall: 复盘并行子 Agent 共享写目录引发文件覆盖` |
| `discovery:` | 记录模型新特性或反直觉发现 | `discovery: 测出推理模型在超长 System Prompt 下的指令衰减规律` |
| `decision:` | 新增或修正 ADR 决策 | `decision(ADR-002): 用确定性状态机替代纯 Prompt 编排审批流` |
| `distill:` | 提炼沉淀到横向知识库 / 最佳实践 | `distill(BP-002): 沉淀 Agent 评估集冷启动构建手册` |

---

## 六、像网站一样访问（本地预览 & GitHub Pages 自动上线）

本仓库已内置 **VitePress 静态文档站 + 目录自动生成侧边栏 + 本地全文搜索 + GitHub Pages 自动部署工作流**。平时只需专注写纯 Markdown 并 `git push`，无需手动维护导航配置。

### 1. 本地当作网站打开预览
```bash
npm install
npm run docs:dev
```
启动后浏览器访问终端输出的本地地址（默认 `http://localhost:5173`），支持 `Cmd/Ctrl + K` 全文检索、深浅色模式与右侧标题大纲。

### 2. 部署到 GitHub Pages（云端随时随地访问）
1. 在 GitHub 新建仓库并推送本地 `main` 分支：
   ```bash
   git remote add origin <你的仓库地址>
   git push -u origin main
   ```
2. 打开 GitHub 仓库网页 → **Settings** → **Pages** → **Build and deployment** → 将 **Source** 选为 **GitHub Actions**。
3. 之后每次 `git push` 到 `main`，`.github/workflows/deploy-pages.yml` 会自动编译发布网站（访问地址为 `https://<用户名>.github.io/<仓库名>/`）。

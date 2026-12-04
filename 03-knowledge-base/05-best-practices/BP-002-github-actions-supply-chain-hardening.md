---
id: "BP-002"
type: "BP"
title: "GitHub Actions 供应链与自动化流水线安全基线准则"
date: "2026-12-05"
status: "实战反复验证"
domains: ["工程化设计", "CI/CD 供应链安全"]
tags: ["github-actions", "supply-chain", "sha-pinning", "least-privilege"]
related: ["ADR-002", "PIT-002"]
---

# BP-002：GitHub Actions 供应链与自动化流水线安全基线准则

- **日期**：2026-12-05
- **类型**：`BP`
- **状态**：`实战反复验证`
- **关联脉络**：[ADR-002](../04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md) · [PIT-002](../../02-field-notes/pitfalls/PIT-002-vitepress-inline-code-vue-mustache-collision.md)
- **所属领域**：`工程化设计` · `CI/CD 供应链安全`

---
## 1. 核心原则（一句话记住）

> **任何自动化流水线都必须视为高价值攻击面：所有第三方/官方 Action 必须锁定完整 40 位 Commit SHA，默认零权限起步，并把安全规范写成确定性静态门禁。**

---

## 2. 为什么要这么做？（Why It Matters）

使用 `@v4`、`@main` 等可变引用（Mutable Tag/Branch）时，一旦上游仓库遭遇凭据窃取并恶意重打 Tag（如历史上的供应链投毒事件），所有下游仓库的 CI Runner 将在毫无感知的情况下执行恶意代码，导致 `GITHUB_TOKEN`、云凭据或构建产物被篡改。

---

## 3. 正反模式对照（Do's vs Don'ts）

| ❌ 反模式（Anti-Pattern） | ✅ 最佳实践（Best Practice） |
| :--- | :--- |
| `uses: actions/checkout@v4` 使用浮动 Tag | `uses: actions/checkout@<40位SHA> # v7.0.1` 锁定不可变提交哈希，配合 Dependabot 自动更新 |
| 顶层直接授予宽泛 `write` 权限或继承默认权限 | 顶层显式声明 `permissions: {}`，按构建 Job（只读）与部署 Job（最小发布权限）物理隔离 |
| `checkout` 默认保留凭据 + 执行 `npm install` | 强制 `persist-credentials: false` + 锁文件 `npm ci --ignore-scripts` 封堵安装期脚本投毒 |
| 在 `run:` 中直接拼接 `${{ github.event... }}` | 通过 `env:` 环境变量中转外部输入，并在 `pre-commit` / CI 中静态拦截直接插值 |

---

## 4. 落地自检清单（Actionable Checklist）

- [ ] **40 位 SHA 校验**：`.github/workflows/*.yml` 中所有外部 `uses:` 是否全部为精确 40 位小写十六进制哈希？
- [ ] **默认零权限**：Workflow 根级是否声明了 `permissions: {}`，且构建与发布是否拆分为独立 Job？
- [ ] **防凭据落地与超时熔断**：`actions/checkout` 是否配置了 `persist-credentials: false`？每个 Job 是否配置了 `timeout-minutes`？
- [ ] **依赖确定性安装**：Node/Python 等包管理器是否锁定了 Lockfile 并禁用了非必要的安装期钩子（如 `npm ci --ignore-scripts`）？
- [ ] **自动化静态门禁**：是否有确定性脚本在每次提交前自动审计上述规则，防止后续协作回退？

---

## 5. 适用边界与例外（Boundaries & Exceptions）

- **适用条件**：所有包含 `.github/workflows/` 的公开或私有代码库、文档站构建流水线及 Agent 自动化巡检仓库。
- **演进维护**：锁定 40 位 SHA 后切忌“锁死不更”，应配套 `.github/dependabot.yml`（`package-ecosystem: github-actions`）按周自动发起哈希升级 PR。

---
id: "PIT-002"
type: "PITFALL"
title: "VitePress 将行内代码中的双花括号模板误解析为 Vue 表达式导致构建崩溃"
date: "2026-12-05"
status: "Verified"
domains: ["工程化设计", "知识库基础设施"]
tags: ["vitepress", "vue-compiler", "prompt-template", "v-pre"]
related: ["BP-002", "ADR-002"]
---

# PIT-002：VitePress 将行内代码中的双花括号模板误解析为 Vue 表达式导致构建崩溃

- **日期**：2026-12-05
- **类型**：`PITFALL`
- **状态**：`Verified`
- **所属领域**：`工程化设计` · `知识库基础设施`
- **关联脉络**：[BP-002](../../03-knowledge-base/05-best-practices/BP-002-github-actions-supply-chain-hardening.md) · [ADR-002](../../03-knowledge-base/04-decisions/ADR-002-cross-project-kb-engine-and-gated-sync.md)

---
## 1. 现场还原（What Happened）

在沉淀包含 GitHub Actions 表达式 `${{ github.event... }}` 或 Prompt 占位符 `{{system_prompt}}` 的 Markdown 笔记时，尽管已用反引号包裹为行内代码，`vitepress build` 仍抛出 `[vite:vue] Error parsing JavaScript expression` 导致整站构建中断。

---

## 2. 根因剖析与共性场景抽象（Root Cause & Abstraction）

VitePress 将整篇 Markdown 编译为 Vue 单文件组件（SFC）。围栏代码块默认带有 `v-pre` 保护，但默认 `code_inline` 渲染出的 `<code>...</code>` 未附带 `v-pre`，导致凡是在行内代码中记录 Prompt 变量模板、Jinja2、Helm 或 CI 表达式的场景都会触发 Vue Mustache 插值解析。

---

## 3. 通用解法 / 行动启示（Generalizable Solution）

不做单篇文档转义打补丁，而是在 `.vitepress/config.mts` 的 `markdown.config` 中重写 `md.renderer.rules.code_inline` 统一注入 `<code v-pre>`；同时在 `scripts/kb.py verify` 中拦截正文反引号之外裸露的双花括号。

---

## 4. 验证对比（Before vs After）

保留纯正标准 Markdown 写法无需任何转义，`npm run docs:build` 在 1.55 秒内零报错完成全站构建。

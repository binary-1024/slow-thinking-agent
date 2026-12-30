import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig, type DefaultTheme } from 'vitepress'

const ROOT_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const IGNORED_DIRS = new Set([
  '.git',
  '.github',
  '.vitepress',
  'node_modules',
  '.obsidian',
  '.vscode',
  '.idea',
  'skills',
  'scripts',
  'tests'
])

/**
 * 递归扫描仓库内所有 README.md，生成精确的 VitePress 路由重写映射，
 * 使同一份 README.md 在 GitHub/Obsidian 文件夹视图与 VitePress 网站主页双端兼容。
 */
function collectReadmeRewrites(dir = ROOT_DIR, relPrefix = ''): Record<string, string> {
  const rewrites: Record<string, string> = {}
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (IGNORED_DIRS.has(entry.name)) continue
      Object.assign(
        rewrites,
        collectReadmeRewrites(
          path.join(dir, entry.name),
          relPrefix ? `${relPrefix}/${entry.name}` : entry.name
        )
      )
    } else if (entry.isFile() && entry.name === 'README.md') {
      const src = relPrefix ? `${relPrefix}/README.md` : 'README.md'
      const dest = relPrefix ? `${relPrefix}/index.md` : 'index.md'
      rewrites[src] = dest
    }
  }
  return rewrites
}

/**
 * 剥离 YAML Frontmatter 与代码围栏后提取首个一级标题，消除 YAML/Bash `# 注释` 误匹配。
 */
function extractTitle(absFilePath: string, fallback: string): string {
  try {
    const raw = fs.readFileSync(absFilePath, 'utf-8')
    const withoutFm = raw.replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n/, '')
    const withoutFences = withoutFm.replace(/^[ \t]*(`{3,}|~{3,})[\s\S]*?^[ \t]*\1/gm, '')
    const match = withoutFences.match(/^#\s+(.+)$/m)
    return match ? match[1].replace(/`([^`]*)`/g, '$1').trim() : fallback
  } catch {
    return fallback
  }
}

/**
 * 自动扫描指定相对目录下的所有 Markdown 文档生成侧边栏条目（启用数字自然排序，确保 J-2 在 J-10 前）。
 */
function autoItems(relDir: string, overviewLabel = '目录概览'): DefaultTheme.SidebarItem[] {
  const absDir = path.join(ROOT_DIR, relDir)
  if (!fs.existsSync(absDir)) return []

  const items: DefaultTheme.SidebarItem[] = []
  const readmePath = path.join(absDir, 'README.md')
  if (fs.existsSync(readmePath)) {
    items.push({ text: overviewLabel, link: `/${relDir}/` })
  }

  const files = fs
    .readdirSync(absDir, { withFileTypes: true })
    .filter((e) => e.isFile() && e.name.endsWith('.md') && e.name !== 'README.md')
    .map((e) => e.name)
    .sort((a, b) => a.localeCompare(b, 'zh-CN', { numeric: true }))

  for (const file of files) {
    const slug = file.replace(/\.md$/, '')
    items.push({
      text: extractTitle(path.join(absDir, file), slug),
      link: `/${relDir}/${slug}`
    })
  }
  return items
}

// 自动适配本地开发 ('/')、自定义域名/Cloudflare Pages ('/') 与 GitHub Pages 项目子路径 ('/<repo>/')
const repoName = process.env.GITHUB_REPOSITORY?.split('/')[1]
const isUserSite = repoName?.endsWith('.github.io')
const base =
  process.env.VITEPRESS_BASE ||
  (process.env.GITHUB_ACTIONS && repoName && !isUserSite ? `/${encodeURI(repoName)}/` : '/')

export default defineConfig({
  lang: 'zh-CN',
  title: '慢慢思考：Agent 开发与设计',
  description: '从一个念头到架构与工程落地的决策推演与经验知识库',
  base,
  lastUpdated: true,
  srcExclude: ['AGENTS.md', 'skills/**', 'scripts/**', 'tests/**', '**/node_modules/**'],
  rewrites: collectReadmeRewrites(),

  markdown: {
    config(md) {
      // 1. 为所有行内代码 `...` 注入 v-pre，防止 Prompt 模板 `{{var}}` 或 CI `${{ ... }}` 触发 Vue 插值编译崩溃
      const defaultCodeInline = md.renderer.rules.code_inline!
      md.renderer.rules.code_inline = (tokens, idx, options, env, self) => {
        const rendered = defaultCodeInline(tokens, idx, options, env, self)
        return rendered.replace(/^<code\b/, '<code v-pre')
      }

      // 2. 将相对链接中的 README.md 自动归一化为 index.md（及兜底替换 README.html -> index.html），
      // 解决 VitePress rewrites 下编译产物生成 index.html 而正文链接指向 README.html 导致线上 404 的问题
      const defaultLinkOpen =
        md.renderer.rules.link_open ||
        ((tokens, idx, options, _env, self) => self.renderToken(tokens, idx, options))
      md.renderer.rules.link_open = (tokens, idx, options, env, self) => {
        const token = tokens[idx]
        const href = token.attrGet('href')
        if (href && !/^(?:https?:|mailto:|#)/i.test(href)) {
          const normalized = href.replace(/(^|\/)README\.md([#?].*)?$/, '$1index.md$2')
          if (normalized !== href) {
            token.attrSet('href', normalized)
          }
        }
        const rendered = defaultLinkOpen(tokens, idx, options, env, self)
        return rendered.replace(/(href="[^"]*?\/)README\.html([#?"])/g, '$1index.html$2')
      }
    }
  },

  themeConfig: {
    siteTitle: '慢慢思考<span class="notes-subtitle">：Agent 开发与设计</span>',
    nav: [
      { text: '笔记目录', link: '/' },
      { text: '闪念池', link: '/00-inbox/' },
      { text: '全链路推演', link: '/01-journeys/' },
      { text: '实战经验', link: '/02-field-notes/' },
      { text: '知识库', link: '/03-knowledge-base/' },
      { text: '状态看板', link: '/STATUS' },
      { text: '模板', link: '/templates/' }
    ],

    sidebar: [
      {
        text: '📌 全局导航',
        collapsed: false,
        items: [
          { text: '知识库总览', link: '/' },
          { text: '当前思考看板 (STATUS)', link: '/STATUS' }
        ]
      },
      {
        text: '💡 00-闪念捕手 (Inbox)',
        collapsed: false,
        items: autoItems('00-inbox', '闪念池说明')
      },
      {
        text: '🧭 01-全链路推演录 (Journeys)',
        collapsed: false,
        items: autoItems('01-journeys', '推演录索引')
      },
      {
        text: '🧪 02-实战经验池 (Field Notes)',
        collapsed: false,
        items: [
          { text: '经验池总览', link: '/02-field-notes/' },
          {
            text: '✅ 好的经验 (Wins)',
            collapsed: true,
            items: autoItems('02-field-notes/wins', 'Wins 索引')
          },
          {
            text: '🪤 踩坑实录 (Pitfalls)',
            collapsed: false,
            items: autoItems('02-field-notes/pitfalls', 'Pitfalls 索引')
          },
          {
            text: '🔭 新发现 (Discoveries)',
            collapsed: true,
            items: autoItems('02-field-notes/discoveries', 'Discoveries 索引')
          }
        ]
      },
      {
        text: '📚 03-结构化知识库',
        collapsed: false,
        items: [
          { text: '五大知识域总览', link: '/03-knowledge-base/' },
          {
            text: '01-场景拆解',
            collapsed: true,
            items: autoItems('03-knowledge-base/01-scenarios', '场景审视框架')
          },
          {
            text: '02-架构设计',
            collapsed: true,
            items: autoItems('03-knowledge-base/02-architecture', '架构专题导览')
          },
          {
            text: '03-工程化设计',
            collapsed: true,
            items: autoItems('03-knowledge-base/03-engineering', '工程化支柱')
          },
          {
            text: '04-决策与实践 (ADR)',
            collapsed: false,
            items: autoItems('03-knowledge-base/04-decisions', 'ADR 决策索引')
          },
          {
            text: '05-最佳实践',
            collapsed: false,
            items: autoItems('03-knowledge-base/05-best-practices', '最佳实践索引')
          }
        ]
      },
      {
        text: '🛠️ 慢思考模板集',
        collapsed: true,
        items: autoItems('templates', '模板使用说明')
      }
    ],

    search: {
      provider: 'local',
      options: {
        translations: {
          button: { buttonText: '搜索思考与经验...', buttonAriaLabel: '搜索文档' },
          modal: {
            noResultsText: '未找到相关内容',
            resetButtonTitle: '清除查询条件',
            footer: { selectText: '选择', navigateText: '切换', closeText: '关闭' }
          }
        }
      }
    },

    outline: {
      level: [2, 3],
      label: '本页思考脉络'
    },

    lastUpdated: {
      text: '最近演进于'
    },

    docFooter: {
      prev: '上一篇',
      next: '下一篇'
    }
  }
})

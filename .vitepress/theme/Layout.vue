<script setup lang="ts">
import DefaultTheme from 'vitepress/theme'
</script>

<template>
  <DefaultTheme.Layout>
    <template #nav-bar-content-before>
      <!-- 同一域名下的书房由独立站点提供。用 _self 让浏览器直接打开书房，绕过 VitePress 路由。 -->
      <a class="library-home" href="https://binary-1024.github.io/library/" target="_self"
         aria-label="返回书房，人工智能书房" title="返回人工智能书房">
        <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24"
             fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round">
          <path d="M3.5 10.5 12 3l8.5 7.5V21H15v-7H9v7H3.5Z"/>
        </svg>
        返回书房
      </a>
    </template>
  </DefaultTheme.Layout>
</template>

<style>
.library-home {
  display: inline-flex;
  align-items: center;
  flex: none;
  gap: 5px;
  min-height: 40px;
  padding: 0 10px;
  border-radius: 8px;
  color: var(--vp-c-brand-1);
  background: var(--vp-c-brand-soft);
  font-size: 13px;
  font-weight: 500;
}
.library-home:hover { background: var(--vp-c-brand-3); color: var(--vp-c-white); }
.library-home:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 3px; }

/* 读长文时保留书房入口，并为本页目录留出独立的一行。 */
@media (max-width: 959px) {
  .Layout .VPNav { position: sticky; max-width: 100vw; }
  .Layout .VPLocalNav { top: var(--vp-nav-height); }
}
@media (max-width: 959px) and (min-width: 768px), (max-width: 475px) {
  .VPNav .notes-subtitle { display: none; }
}
@media (max-width: 360px) {
  .VPNav .VPNavBar .content-body { column-gap: 0; }
}
@media (min-width: 768px) and (max-width: 1239px) {
  .VPNav .VPNavBarSearch { padding-left: 8px; }
  .VPNav .DocSearch-Button-Placeholder, .VPNav .DocSearch-Button-Keys { display: none; }
  .VPNav .DocSearch-Button .DocSearch-Search-Icon { margin-right: 0; }
  .VPNav .VPNavBarMenuLink { padding: 0 5px; font-size: 13px; }
}
@media (min-width: 1240px) {
  .VPNav .VPNavBarSearch { padding-left: 16px; }
}
</style>

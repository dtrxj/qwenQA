<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { demo } from '../demo.js'
import { api, live, preview } from '../api.js'

const props = defineProps({ projects: Boolean, sidebar: Boolean })
const route = useRoute()
const router = useRouter()
const isManager = computed(() => demo.project?.role === '项目管理者')
const projectLinks = computed(() => [
  ['项目看板', 'dashboard'], ['用例集', 'suites'],
  ...(isManager.value ? [['项目成员', 'members']] : []),
])
const projectSection = computed(() => ['dashboard', 'members'].includes(route.name) ? route.name : 'suites')
const links = computed(() => props.projects
  ? [['全部项目', 'all'], ['我管理的', 'owned'], ['我参与的', 'joined']]
  : [
      ['看板', 'dashboard'], ['用例集', 'suites'],
      ...(isManager.value ? [['成员', 'members']] : []),
      ['质量报告', 'report'], ['版本历史', 'versions'],
    ])
const selected = computed(() => props.projects
  ? route.query.scope || 'all'
  : route.name === 'cases' ? 'suites' : route.name)
const notifications = ref(false)
const accountMenu = ref(false)
const logoutError = ref('')
async function signOut() {
  try {
    await api('/auth/logout', { method: 'POST' })
    live.user = null
    demo.projects = []
    demo.projectId = demo.suiteId = ''
    await router.push({ name: 'login' })
  } catch (error) {
    logoutError.value = error.message
  }
}
function to(name) {
  return props.projects ? { name: 'projects', query: name === 'all' ? {} : { scope: name } } : { name }
}
</script>

<template>
  <aside v-if="sidebar" aria-label="项目侧边栏" class="hidden lg:sticky lg:top-0 lg:flex h-screen w-64 shrink-0 flex-col justify-between gap-gutter-xl overflow-y-auto border-r border-light-outline-variant bg-light-surface-container-lowest p-gutter-lg">
    <div class="flex flex-col gap-gutter-lg">
      <RouterLink :to="{ name: 'projects' }" class="flex items-center gap-gutter-sm px-1" aria-label="QwenQA 项目列表">
        <span class="flex h-8 w-8 items-center justify-center rounded-md bg-warning text-on-warning">
          <span class="material-symbols-outlined text-[18px]" aria-hidden="true">fact_check</span>
        </span>
        <span class="font-headline text-title-lg text-light-on-surface">QwenQA</span>
      </RouterLink>

      <RouterLink :to="{ name: 'projects' }" class="flex items-center gap-gutter-sm rounded-full border border-light-outline-variant bg-light-surface-container-low px-3 py-2 font-label text-label-md text-light-on-surface-variant hover:bg-light-surface-container">
        <span class="material-symbols-outlined text-[16px]" aria-hidden="true">arrow_back</span>
        返回项目列表
      </RouterLink>

      <RouterLink :to="{ name: 'dashboard' }" class="flex flex-col gap-1 rounded-md border border-light-outline-variant bg-light-surface-container-low p-3 hover:bg-light-surface-container">
        <span class="font-label text-label-md text-light-on-surface-variant">当前项目</span>
        <span class="break-words font-title text-title-sm text-light-on-surface">{{ demo.project?.title }}</span>
        <span class="mt-1 self-start rounded-full bg-light-secondary-container px-2 py-0.5 font-label text-label-md text-light-on-secondary-container">{{ demo.project?.role }}</span>
      </RouterLink>

      <nav aria-label="项目导航" class="flex flex-col gap-gutter-xs">
        <RouterLink v-for="[label, name] in projectLinks" :key="name" :to="{ name }"
          :aria-current="projectSection === name ? (route.name === name ? 'page' : 'location') : undefined"
          class="flex items-center gap-gutter-sm rounded-full px-3.5 py-2.5 font-label text-label-lg"
          :class="projectSection === name ? 'bg-light-inverse-surface text-light-inverse-on-surface' : 'text-light-on-surface-variant hover:bg-light-surface-container-low'">
          <span v-if="name === 'dashboard'" class="material-symbols-outlined text-[18px]" aria-hidden="true">dashboard</span>
          <span v-else-if="name === 'suites'" class="material-symbols-outlined text-[18px]" aria-hidden="true">folder_copy</span>
          <span v-else class="material-symbols-outlined text-[18px]" aria-hidden="true">group</span>
          {{ label }}
        </RouterLink>
      </nav>
    </div>

    <div class="border-t border-light-outline-variant pt-gutter-md">
      <div class="flex items-center gap-gutter-sm">
        <span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-light-inverse-surface font-label text-label-md text-light-inverse-on-surface" aria-hidden="true">{{ demo.account[0] }}</span>
        <div class="min-w-0 flex-1">
          <div class="truncate font-body text-body-md font-medium text-light-on-surface">{{ demo.account }}</div>
          <div v-if="live.user?.account" class="truncate font-mono text-mono-sm text-light-on-surface-variant" :title="live.user.account">{{ live.user.account }}</div>
        </div>
        <RouterLink v-if="preview" :to="{ name: 'login' }" class="shrink-0 text-label-md text-light-primary">退出预览</RouterLink>
        <button v-else type="button" class="shrink-0 text-label-md text-light-primary hover:underline" @click="signOut">退出登录</button>
      </div>
      <p v-if="logoutError" role="alert" class="mt-2 text-body-sm text-light-error">{{ logoutError }}</p>
    </div>
  </aside>

  <header v-else class="flex flex-wrap items-center justify-between gap-gutter-md" :class="{ 'lg:hidden': !projects }">
    <RouterLink :to="{ name: 'projects' }" class="flex items-center gap-gutter-sm" aria-label="QwenQA 项目列表">
      <span class="w-9 h-9 rounded-md bg-warning flex items-center justify-center text-on-warning shadow-sm">
        <span class="material-symbols-outlined text-[20px]" aria-hidden="true">fact_check</span>
      </span>
      <span class="font-headline text-title-lg text-light-on-surface">QwenQA</span>
    </RouterLink>
    <nav :aria-label="projects ? '全局导航' : '项目导航'"
      class="hidden md:flex items-center gap-gutter-xs p-1 rounded-full bg-light-surface-container-lowest border border-light-outline-variant shadow-sm">
      <RouterLink v-for="[label, name] in links" :key="name" :to="to(name)"
        :aria-current="selected === name ? 'page' : undefined" class="px-4 py-1.5 rounded-full font-label text-label-lg whitespace-nowrap"
        :class="selected === name ? 'bg-light-inverse-surface text-light-inverse-on-surface' : 'text-light-on-surface-variant hover:text-light-on-surface'">
        {{ label }}
      </RouterLink>
    </nav>
    <div class="flex items-center gap-gutter-sm">
      <details class="relative md:hidden">
        <summary class="icon-button cursor-pointer list-none" aria-label="导航菜单">
          <span class="material-symbols-outlined text-[18px]" aria-hidden="true">menu</span>
        </summary>
        <nav aria-label="移动端导航" class="header-popover">
          <RouterLink v-for="[label, name] in links" :key="name" :to="to(name)"
            :aria-current="selected === name ? 'page' : undefined" class="block px-3 py-2 rounded-md hover:bg-light-surface">
            {{ label }}
          </RouterLink>
        </nav>
      </details>
      <button type="button" aria-label="搜索" class="icon-button" @click="demo.searchRequested++">
        <span class="material-symbols-outlined text-[18px]" aria-hidden="true">search</span>
      </button>
      <div class="relative">
        <button type="button" class="icon-button" aria-label="通知" :aria-expanded="notifications" @click="notifications = !notifications">
          <span class="material-symbols-outlined text-[18px]" aria-hidden="true">notifications</span>
          <span v-if="!notifications" class="absolute top-2 right-2 w-2 h-2 rounded-full bg-light-error"></span>
        </button>
        <div v-if="notifications" class="header-popover">暂无新通知</div>
      </div>
      <div class="relative">
        <button type="button" class="w-9 h-9 rounded-full bg-light-inverse-surface text-light-inverse-on-surface flex items-center justify-center font-label text-label-md"
          :aria-expanded="accountMenu" :title="demo.account" @click="accountMenu = !accountMenu">{{ demo.account[0] }}</button>
        <div v-if="accountMenu" class="header-popover">
          <p class="mb-2">{{ demo.account }} <span v-if="demo.project">· {{ demo.project.role }}</span></p>
          <RouterLink v-if="preview" :to="{ name: 'login' }" class="text-light-primary">返回登录</RouterLink>
          <button v-else class="text-light-primary" @click="signOut">退出登录</button>
          <p v-if="logoutError" role="alert" class="mt-2 text-light-error">{{ logoutError }}</p>
        </div>
      </div>
    </div>
  </header>
</template>

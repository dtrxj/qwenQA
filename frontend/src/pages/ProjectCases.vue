<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import ProjectHeader from '../components/ProjectHeader.vue'
import { api, preview } from '../api.js'
import { demo, types } from '../demo.js'

const route = useRoute()
const kind = computed(() => types.includes(route.query.type) ? route.query.type : '')
const groups = ref([])
const selected = ref(null)
const loading = ref(false)
const error = ref('')
const fields = [['setup', '前置条件'], ['data', '测试数据'], ['steps', '操作步骤'], ['expected', '预期结果']]

watch([() => demo.projectId, kind], async ([projectId, type], _, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  groups.value = []
  selected.value = null
  error.value = ''
  if (!type) {
    error.value = '请从项目看板选择一种用例类型。'
    return
  }
  loading.value = true
  try {
    const results = preview ? demo.suites.flatMap(suite => {
      const version = demo.versionsBySuite[suite.id]?.at(-1)
      const cases = version?.cases?.filter(test => test.type === type) || []
      return cases.length ? [{ suiteId: suite.id, suiteTitle: suite.title, version: version.id, cases }] : []
    }) : await api('/projects/' + projectId + '/cases?type=' + encodeURIComponent(type), { signal: controller.signal })
    if (controller.signal.aborted) return
    groups.value = results
    if (groups.value.length) choose(groups.value[0], groups.value[0].cases[0])
  } catch (failure) {
    if (!controller.signal.aborted) error.value = failure.message
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }
}, { immediate: true })

function choose(group, test) {
  selected.value = { group, test }
}
</script>

<template>
  <div class="min-h-screen bg-light-surface text-light-on-surface">
    <div class="screen-container mx-auto flex max-w-7xl flex-col gap-gutter-lg px-page-margin py-gutter-lg">
      <ProjectHeader />
      <RouterLink :to="{ name: 'dashboard', query: { project: demo.projectId } }" class="secondary-button self-start">返回项目看板</RouterLink>
      <header>
        <h1 class="font-headline text-headline-lg">{{ kind ? kind + '测试用例' : '项目正式用例详情' }}</h1>
        <p class="mt-1 text-body-sm text-light-on-surface-variant">{{ demo.project?.title }} · 各用例集最新正式版本</p>
      </header>
      <p v-if="error" role="alert" class="status-note">{{ error }}</p>
      <p v-else-if="loading" role="status" class="status-note">正在加载正式用例…</p>
      <p v-else-if="!groups.length" class="status-note">本项目的最新正式版本暂无{{ kind }}测试用例。</p>
      <main v-else class="grid items-start gap-gutter-lg lg:grid-cols-12">
        <div class="surface-card lg:col-span-6">
          <section v-for="group in groups" :key="group.suiteId" class="mb-gutter-md last:mb-0">
            <h2 class="mb-2 break-words font-title text-title-sm">{{ group.suiteTitle }} · {{ group.version }}</h2>
            <ul class="divide-y divide-light-outline-variant">
              <li v-for="test in group.cases" :key="test.id">
                <button @click="choose(group, test)" type="button" class="flex w-full items-start gap-gutter-sm rounded-md px-2 py-2 text-left text-body-sm hover:bg-light-surface-container-low"
                  :aria-pressed="selected?.group.suiteId === group.suiteId && selected?.test.id === test.id"
                  :class="{ 'bg-light-secondary-container/40': selected?.group.suiteId === group.suiteId && selected?.test.id === test.id }">
                  <span class="shrink-0 font-mono text-light-primary">{{ test.id }}</span>
                  <span class="min-w-0 break-words">{{ test.title }}</span>
                </button>
              </li>
            </ul>
          </section>
        </div>
        <section v-if="selected" aria-label="正式用例详情" class="surface-card lg:col-span-6">
          <p class="break-words text-body-sm text-light-primary">{{ selected.group.suiteTitle }} · {{ selected.group.version }} · {{ selected.test.id }}</p>
          <h2 class="my-2 break-words font-title text-title-md">{{ selected.test.title }}</h2>
          <p class="mb-gutter-md text-body-sm text-light-on-surface-variant">关联需求点 {{ selected.test.point || '待关联' }}</p>
          <dl class="grid gap-gutter-md text-body-sm">
            <div v-for="[field, label] in fields" :key="field">
              <dt class="font-semibold">{{ label }}</dt>
              <dd class="mt-1 whitespace-pre-wrap break-words text-light-on-surface-variant">{{ selected.test[field] || '—' }}</dd>
            </div>
          </dl>
        </section>
      </main>
    </div>
  </div>
</template>

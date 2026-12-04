<script setup>
import { computed, ref } from 'vue'
import { live, loadSuite } from '../api.js'
import { demo, dimensions, SUITE_NAME_LIMIT, types } from '../demo.js'

const newError = ref('')
const loading = ref(false)
const last = computed(() => demo.versions.at(-1))
const report = computed(() => last.value?.report)
const trend = computed(() => demo.versions.filter(version => version.report))
function reportLink(version, coverage) {
  return { name: 'report', query: { project: demo.projectId, suite: demo.suiteId, version, coverage } }
}
function shortSuiteName(title) {
  const characters = Array.from(title)
  return characters.length > SUITE_NAME_LIMIT ? characters.slice(0, SUITE_NAME_LIMIT - 1).join('') + '…' : title
}
async function selectSuite(event) {
  const id = event.target.value
  loading.value = true
  newError.value = ''
  try { await loadSuite(id) } catch (error) {
    event.target.value = demo.suiteId
    newError.value = error.message
  } finally { loading.value = false }
}
</script>

<template>
  <main class="grid grid-cols-1 gap-gutter-lg lg:grid-cols-12">
    <p v-if="!demo.suites.length" class="surface-card lg:col-span-12">项目暂无用例集。点击「新建用例集」录入需求并生成首个版本。</p>
    <template v-else>
      <section class="surface-card lg:col-span-8">
        <header class="flex flex-wrap items-center justify-between gap-gutter-md">
          <div><h2 class="font-title text-title-md">五维质量评估</h2><p class="mt-1 text-body-sm text-light-on-surface-variant">{{ last?.id || '暂无版本' }} · {{ report?.time || '待评估' }}</p></div>
          <div class="relative w-64 max-w-full">
            <select :value="demo.suiteId" :title="demo.suite?.title" class="edit-select truncate pr-9 disabled:cursor-wait" aria-label="选择用例集" :disabled="loading" @change="selectSuite">
              <option v-for="suite in demo.suites" :key="suite.id" :value="suite.id" :title="suite.title">{{ shortSuiteName(suite.title) }}</option>
            </select>
            <span class="material-symbols-outlined pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[18px] text-light-on-surface-variant" aria-hidden="true">expand_more</span>
          </div>
        </header>
        <p v-if="newError" role="alert" class="mt-3 text-body-sm text-light-error">{{ newError }}</p>
        <div v-if="report" class="my-5 grid grid-cols-5 items-end gap-gutter-sm sm:gap-gutter-md">
          <div v-for="(score, index) in report.scores" :key="index" class="flex h-56 min-w-0 flex-col items-center justify-end gap-1 text-center">
            <span class="text-body-sm text-light-on-surface-variant">{{ dimensions[index] }} ({{ report.weights[index] }}%)</span>
            <b class="font-headline text-title-md tabular-nums">{{ score.toFixed(1) }}</b>
            <div class="stripe-blue-soft w-full rounded-t-md" :style="{ height: Math.max(2, score * 1.4) + 'px' }"></div>
          </div>
        </div>
        <p v-else class="status-note mt-gutter-md">当前正式版本还没有评估报告。</p>
        <RouterLink v-if="last" :to="reportLink(last.id)" class="secondary-button mt-gutter-md">{{ report ? '查看正式版本报告' : '查看评估状态' }}</RouterLink>
      </section>
      <section class="surface-card flex flex-col justify-between gap-gutter-lg lg:col-span-4">
        <h2 class="font-title text-title-md">加权质量总分</h2>
        <p class="font-display text-display-lg tabular-nums">{{ report ? report.score.toFixed(1) : '—' }}</p>
        <div v-if="report" class="grid gap-3 text-body-sm">
          <div class="flex justify-between"><span>已验证需求点</span><span class="font-mono">{{ report.covered }} / {{ report.pointsCount }}</span></div>
          <div class="h-2 overflow-hidden rounded-full bg-light-surface"><div class="stripe-green h-full" :style="{ width: report.scores[0] + '%' }"></div></div>
          <RouterLink :to="reportLink(last.id, 'missing')" class="flex justify-between gap-2 rounded-sm text-light-primary hover:underline">
            <span>未覆盖需求点</span><span class="font-mono">{{ report.pointsCount - report.covered }}</span>
          </RouterLink>
        </div>
      </section>
      <section class="surface-card lg:col-span-4">
        <h2 class="font-title text-title-md">版本评分趋势</h2>
        <div v-if="trend.length" class="mt-3 flex min-h-36 items-end gap-2 overflow-x-auto">
          <RouterLink v-for="version in trend" :key="version.id" :to="reportLink(version.id)"
            class="flex min-w-14 flex-1 flex-col items-center gap-1 text-body-sm">
            <span class="font-mono">{{ version.report.score.toFixed(1) }}</span>
            <span class="w-full rounded-t-sm border-t-2 border-rose-accent bg-rose-container" :style="{ height: Math.max(2, version.report.score) + 'px' }"></span>
            <span>{{ version.id }}</span>
          </RouterLink>
        </div>
        <p v-else class="status-note mt-3">暂无已评估版本。</p>
      </section>
      <section class="surface-card lg:col-span-4">
        <h2 class="font-title text-title-md">项目正式用例与类型</h2>
        <p class="mt-2 font-display text-display-lg">{{ demo.project.cases }}</p>
        <div class="mt-2 grid gap-2 text-body-sm">
          <RouterLink v-for="kind in types" :key="kind" :to="{ name: 'project-cases', query: { project: demo.projectId, type: kind } }"
            class="flex justify-between gap-2 rounded-sm text-light-primary hover:underline">
            <span>{{ kind }}</span><span class="font-mono">{{ live.distribution[kind] || 0 }}</span>
          </RouterLink>
        </div>
      </section>
      <section class="insight-gradient rounded-lg p-gutter-xl text-white lg:col-span-4">
        <h2 class="font-title text-title-md">需求覆盖概况</h2>
        <template v-if="report">
          <p class="mt-3 font-display text-display-lg">{{ report.scores[0].toFixed(1) }}%</p>
          <RouterLink :to="reportLink(last.id, 'all')" class="mt-2 block rounded-sm text-body-sm underline underline-offset-4">
            {{ report.covered }} 个已验证，{{ report.pointsCount - report.covered }} 个待补充。
          </RouterLink>
        </template>
        <p v-else class="mt-3 text-body-sm">完成正式版本评估后展示覆盖情况。</p>
      </section>
    </template>
  </main>
</template>

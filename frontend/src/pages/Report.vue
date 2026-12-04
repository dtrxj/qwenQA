<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { usePrototype } from '../prototype.js'
import PrototypeDialog from '../components/PrototypeDialog.vue'
import ProjectHeader from '../components/ProjectHeader.vue'
import SuiteNavigation from '../components/SuiteNavigation.vue'
const { act, go, message, dialog, closeDialog, submitDialog, form, demo, report, isDefaultReport, dimensions, total, runEvaluation, activeVersion, pending, preview, live } = usePrototype('Report')
const staleReport = computed(() => !preview && report.value && live.ruleset && report.value.ruleset !== live.ruleset)
const route = useRoute()
const coverageMode = computed(() => ['all', 'missing'].includes(route.query.coverage) ? route.query.coverage : '')
const coverageRows = computed(() => {
  const points = report.value?.coverage || []
  return coverageMode.value === 'missing' ? points.filter(point => !point.covered) : points
})
</script>

<template>
<div class="min-h-screen md:min-h-[1024px] bg-light-surface text-light-on-surface font-body">
<div class="screen-container max-w-7xl mx-auto px-page-margin py-gutter-lg flex flex-col gap-gutter-lg">
    <!-- Shared Project App Shell Header -->
    <ProjectHeader />
    <SuiteNavigation detail />

    <!-- Report Header & Actions -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="flex flex-col gap-gutter-xs">
        <div class="flex items-center gap-gutter-sm">
          <h1 class="font-headline text-headline-lg text-light-on-surface" data-design-text-token="headline-lg">质量评估报告</h1>
          <span class="px-2.5 py-0.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-mono text-mono-sm text-light-on-surface" data-design-text-token="mono-sm">{{ activeVersion?.id || (isDefaultReport ? "V1.0 正式版本" : "工作稿") }}</span>
        </div>
        <p class="font-body text-body-sm text-light-on-surface-variant">{{ demo.project.title }} · {{ demo.suite?.title }} · {{ report?.time || (isDefaultReport ? "2026-12-01 16:20" : "待评估") }}</p>
      </div>

      <div class="flex flex-wrap items-center gap-gutter-sm">
        <button v-if="report || isDefaultReport" @click="act($event)" :disabled="pending" type="button" class="secondary-button">
          <span class="material-symbols-outlined text-[16px]" aria-hidden="true">picture_as_pdf</span>
          <span>导出 PDF 报告</span>
        </button>
        <button v-if="report && (!activeVersion || staleReport)" @click="runEvaluation" :disabled="pending" type="button" class="secondary-button">
          {{ pending ? '正在评估…' : staleReport ? '按新规则重评' : '重新评估工作稿' }}
        </button>
        <button v-if="!staleReport && !activeVersion && (report?.issues.length || isDefaultReport)" @click="go('optimize')" :disabled="pending" type="button" class="primary-button">
          <span class="material-symbols-outlined text-[16px]" aria-hidden="true">auto_awesome</span>
          <span>生成优化建议{{ preview ? ' (5)' : '' }}</span>
        </button>
      </div>
    </div>

    <SuiteNavigation tabs class="max-lg:hidden" />
    <p v-if="message" role="status" class="status-note">{{ message }}</p>

    <!-- Top Score + 5 Dimensions Bento -->
    <main v-if="isDefaultReport" class="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
      <!-- Weighted Total Score Card (4 cols) -->
      <section class="lg:col-span-4 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col justify-between gap-gutter-md">
        <div>
          <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">加权质量总分</h2>
          <p class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">按五维权重加权计算（满分 100）</p>
        </div>
        <div class="flex items-baseline gap-gutter-sm">
          <span class="font-headline text-display-lg tabular-nums text-light-on-surface" data-design-text-token="display-lg">82.6</span>
          <span class="px-2.5 py-0.5 rounded-full bg-warning-container text-on-warning-container font-label text-label-md" data-design-text-token="label-md">发现 5 项待优化问题</span>
        </div>
        <div class="pt-gutter-md border-t border-light-outline-variant flex items-center justify-between font-body text-body-sm">
          <span class="text-light-on-surface-variant">需求覆盖情况</span>
          <span class="font-mono text-mono-sm text-light-on-surface tabular-nums">20 / 24 项已验证 (83.3%)</span>
        </div>
      </section>

      <!-- 5-Dimension Breakdown Card (8 cols) -->
      <section class="lg:col-span-8 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col gap-gutter-md">
        <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">五维得分明细</h2>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-x-gutter-xl gap-y-gutter-md">
          <div class="flex flex-col gap-gutter-xs">
            <div class="flex items-center justify-between font-body text-body-md">
              <span>需求覆盖率 <span class="text-light-on-surface-variant text-body-sm">(权重 30%)</span></span>
              <span class="font-mono text-mono-sm font-semibold tabular-nums">83.3 分</span>
            </div>
            <div class="w-full h-2.5 rounded-full bg-light-surface-container overflow-hidden"><div class="h-full rounded-full stripe-amber" style="width: 83.3%"></div></div>
          </div>

          <div class="flex flex-col gap-gutter-xs">
            <div class="flex items-center justify-between font-body text-body-md">
              <span>完整性 <span class="text-light-on-surface-variant text-body-sm">(权重 25%)</span></span>
              <span class="font-mono text-mono-sm font-semibold tabular-nums">80.0 分</span>
            </div>
            <div class="w-full h-2.5 rounded-full bg-light-surface-container overflow-hidden"><div class="h-full rounded-full stripe-blue" style="width: 80%"></div></div>
          </div>

          <div class="flex flex-col gap-gutter-xs">
            <div class="flex items-center justify-between font-body text-body-md">
              <span>可追溯性 <span class="text-light-on-surface-variant text-body-sm">(权重 20%)</span></span>
              <span class="font-mono text-mono-sm font-semibold tabular-nums">78.5 分</span>
            </div>
            <div class="w-full h-2.5 rounded-full bg-light-surface-container overflow-hidden"><div class="h-full rounded-full stripe-amber" style="width: 78.5%"></div></div>
          </div>

          <div class="flex flex-col gap-gutter-xs">
            <div class="flex items-center justify-between font-body text-body-md">
              <span>规范性 <span class="text-light-on-surface-variant text-body-sm">(权重 15%)</span></span>
              <span class="font-mono text-mono-sm font-semibold tabular-nums">86.0 分</span>
            </div>
            <div class="w-full h-2.5 rounded-full bg-light-surface-container overflow-hidden"><div class="h-full rounded-full stripe-green" style="width: 86%"></div></div>
          </div>

          <div class="flex flex-col gap-gutter-xs">
            <div class="flex items-center justify-between font-body text-body-md">
              <span>冗余度 <span class="text-light-on-surface-variant text-body-sm">(权重 10%)</span></span>
              <span class="font-mono text-mono-sm font-semibold tabular-nums">90.0 分</span>
            </div>
            <div class="w-full h-2.5 rounded-full bg-light-surface-container overflow-hidden"><div class="h-full rounded-full stripe-green" style="width: 90%"></div></div>
          </div>
        </div>
      </section>

      <!-- Issues List with Jump Links (12 cols) -->
      <section class="lg:col-span-12 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col gap-gutter-md">
        <header class="flex flex-wrap items-center justify-between gap-gutter-md">
          <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">问题明细与定位</h2>
          <div class="inline-flex items-center gap-gutter-xs p-1 rounded-full bg-light-surface-container border border-light-outline-variant">
            <button @click="act($event)" type="button" class="px-3 py-1 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-md">全部 (5)</button>
            <button @click="act($event)" type="button" class="px-3 py-1 rounded-full text-light-on-surface-variant font-label text-label-md">需求覆盖率 (2)</button>
            <button @click="act($event)" type="button" class="px-3 py-1 rounded-full text-light-on-surface-variant font-label text-label-md">完整性 (1)</button>
            <button @click="act($event)" type="button" class="px-3 py-1 rounded-full text-light-on-surface-variant font-label text-label-md">可追溯性 (2)</button>
          </div>
        </header>

        <div class="divide-y divide-light-outline-variant">
          <div class="py-3.5 flex flex-wrap items-center justify-between gap-gutter-md">
            <div class="flex flex-col gap-1">
              <div class="flex items-center gap-gutter-sm">
                <span class="px-2.5 py-0.5 rounded-full bg-warning-container text-on-warning-container font-label text-label-md">需求覆盖率</span>
                <span class="font-mono text-mono-sm text-light-primary">REQ-19</span>
                <span class="font-body text-body-md font-medium text-light-on-surface">并发退款幂等校验缺少边界用例</span>
              </div>
              <p class="font-body text-body-sm text-light-on-surface-variant">当前仅有正常单笔退款用例，未覆盖双端同时发起退款请求的并发锁校验与预期提示。</p>
            </div>
            <RouterLink :to="{ name: 'cases', query: { item: 'REQ-19' } }" class="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full bg-light-surface-container-low border border-light-outline-variant font-label text-label-md text-light-primary hover:bg-light-surface-container">
              <span>定位到 REQ-19</span>
              <span class="material-symbols-outlined text-[15px]" aria-hidden="true">open_in_new</span>
            </RouterLink>
          </div>

          <div class="py-3.5 flex flex-wrap items-center justify-between gap-gutter-md">
            <div class="flex flex-col gap-1">
              <div class="flex items-center gap-gutter-sm">
                <span class="px-2.5 py-0.5 rounded-full bg-light-error-container text-light-on-error-container font-label text-label-md">可追溯性</span>
                <span class="font-mono text-mono-sm text-light-primary">TC-014</span>
                <span class="font-body text-body-md font-medium text-light-on-surface">用例步骤与关联需求点 REQ-03 语义不匹配</span>
              </div>
              <p class="font-body text-body-sm text-light-on-surface-variant">TC-014 关联了 REQ-03「超时退券」，但操作步骤仅验证了手动取消订单，建议拆分为两条或修正关联。</p>
            </div>
            <RouterLink :to="{ name: 'cases', query: { item: 'TC-014' } }" class="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full bg-light-surface-container-low border border-light-outline-variant font-label text-label-md text-light-primary hover:bg-light-surface-container">
              <span>定位到 TC-014</span>
              <span class="material-symbols-outlined text-[15px]" aria-hidden="true">open_in_new</span>
            </RouterLink>
          </div>

          <div class="py-3.5 flex flex-wrap items-center justify-between gap-gutter-md">
            <div class="flex flex-col gap-1">
              <div class="flex items-center gap-gutter-sm">
                <span class="px-2.5 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-label text-label-md">完整性</span>
                <span class="font-mono text-mono-sm text-light-primary">TC-022</span>
                <span class="font-body text-body-md font-medium text-light-on-surface">缺少前置条件与具体测试数据</span>
              </div>
              <p class="font-body text-body-sm text-light-on-surface-variant">预期结果表述较模糊（「支付失败提示错误」），未说明具体错误码与按钮恢复状态。</p>
            </div>
            <RouterLink :to="{ name: 'cases', query: { item: 'TC-022' } }" class="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full bg-light-surface-container-low border border-light-outline-variant font-label text-label-md text-light-primary hover:bg-light-surface-container">
              <span>定位到 TC-022</span>
              <span class="material-symbols-outlined text-[15px]" aria-hidden="true">open_in_new</span>
            </RouterLink>
          </div>
        </div>
      </section>
    </main>
<section v-else class="surface-card">
  <template v-if="report"><div class="flex flex-wrap justify-between gap-gutter-md"><h2 class="font-headline text-headline-md">五维质量评估</h2><p class="font-display text-display-lg">{{ total(report.scores) }} 分</p></div>
    <p class="text-body-sm text-light-on-surface-variant">{{ report.model ? 'Qwen ' + report.model + ' 与本地规则' : '本地规则演示' }} · {{ report.covered }} / {{ report.pointsCount }} 个需求点 · {{ report.ruleset }}</p>
    <p v-if="staleReport" class="status-note mt-gutter-sm">这份报告使用旧版评分规则。可在上方按当前规则重新评估本版用例。</p>
    <div class="my-gutter-lg grid gap-gutter-sm sm:grid-cols-5"><div v-for="(value, index) in report.scores" :key="index" class="rounded-md bg-light-surface p-3"><p>{{ dimensions[index] }} <span v-if="report.weights">({{ report.weights[index] }}%)</span></p><b class="tabular-nums">{{ value.toFixed(1) }}</b></div></div>
    <details v-if="report.coverage?.length || coverageMode" id="requirement-coverage" :open="Boolean(coverageMode)" class="my-gutter-lg rounded-md border border-light-outline-variant p-gutter-md">
      <summary class="cursor-pointer font-label">{{ coverageMode === 'missing' ? '未覆盖需求点' : '需求覆盖清单' }}</summary>
      <RouterLink v-if="coverageMode === 'missing'" :to="{ name: 'report', query: { ...route.query, coverage: 'all' } }" class="mt-2 inline-block text-body-sm text-light-primary hover:underline">查看全部需求点</RouterLink>
      <p v-if="!coverageRows.length" class="mt-3 text-body-sm text-light-on-surface-variant">{{ report.coverage?.length ? '该版本没有未覆盖需求点。' : '该版本报告暂无逐条覆盖明细。' }}</p>
      <div v-for="point in coverageRows" :key="point.id" class="mt-3 text-body-sm">
        <p><span class="font-mono">{{ point.id }}</span> · {{ point.covered ? '已验证' : '覆盖不足' }} · {{ point.text }}</p>
        <p v-for="condition in point.missingConditions" :key="condition" class="mt-1 text-light-error">{{ condition }}</p>
        <p v-for="item in point.evidence" :key="item.caseId" class="mt-1 text-light-on-surface-variant">{{ item.caseId }} · {{ item.reason }}</p>
      </div>
    </details>
    <h3 class="font-headline text-title-lg">问题明细与定位</h3><p v-if="!report.issues.length" class="status-note mt-gutter-md">本次评估未发现问题。</p>
    <RouterLink v-for="issue in report.issues" :key="issue.id + issue.dimension" :to="{ name: 'cases', query: { item: issue.id } }" class="mt-2 block rounded-md border border-light-outline-variant p-3"><span class="font-mono text-light-primary">{{ issue.id }}</span> {{ issue.title }}<p class="text-body-sm text-light-on-surface-variant">{{ issue.detail }}</p></RouterLink>
  </template>
  <template v-else><h2 class="font-headline text-headline-md">待评估</h2><p class="my-gutter-md text-light-on-surface-variant">评估结果将在此展示总分、五维得分和需改进的用例。</p><button class="primary-button" :disabled="pending" @click="runEvaluation">{{ pending ? '正在评估…' : '开始评估' }}</button></template>
</section>
  </div>
<PrototypeDialog :dialog="dialog" :form="form" @close="closeDialog" @submit="submitDialog" />
</div>
</template>

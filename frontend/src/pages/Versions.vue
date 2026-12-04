<script setup>
import { computed } from 'vue'
import { usePrototype } from '../prototype.js'
import PrototypeDialog from '../components/PrototypeDialog.vue'
import ProjectHeader from '../components/ProjectHeader.vue'
import SuiteNavigation from '../components/SuiteNavigation.vue'
const { act, message, dialog, closeDialog, submitDialog, form, demo, dimensions, total, fromVersion, toVersion, comparedFrom, comparedTo, preview, differences, pending } = usePrototype('Versions')
const comparableScores = computed(() => {
  const before = comparedFrom.value?.report
  const after = comparedTo.value?.report
  return before && after && ['ruleset', 'mode', 'model'].every(key => before[key] === after[key])
})
const fields = [['title', '标题'], ['type', '类型'], ['point', '需求点'], ['setup', '前置条件'], ['data', '测试数据'], ['steps', '操作步骤'], ['expected', '预期结果']]
</script>

<template>
<div class="min-h-screen md:min-h-[1024px] bg-light-surface text-light-on-surface font-body">
<div class="screen-container max-w-7xl mx-auto px-page-margin py-gutter-lg flex flex-col gap-gutter-lg">
    <!-- Shared Project App Shell Header -->
    <ProjectHeader />
    <SuiteNavigation detail />

    <!-- Page Title & Version Selectors -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="flex flex-col gap-gutter-xs">
        <h1 class="font-headline text-headline-lg text-light-on-surface" data-design-text-token="headline-lg">版本历史与对比</h1>
        <p class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">{{ demo.suite?.title || "选择用例集" }} · 需求基线 {{ demo.suite?.pointsCount || 0 }} 项</p>
      </div>

      <div class="flex flex-wrap items-center gap-gutter-sm">
        <button @click="act($event)" type="button" class="inline-flex items-center gap-gutter-xs px-4 py-2 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-label text-label-md text-light-on-surface hover:bg-light-surface-container-low">
          <span class="material-symbols-outlined text-[16px]" aria-hidden="true">download</span>
          <span>导出 {{ toVersion }} Excel</span>
        </button>
        <button @click="act($event)" :disabled="pending || (!preview && !comparedTo?.report)" type="button" class="primary-button">
          <span class="material-symbols-outlined text-[16px]" aria-hidden="true">picture_as_pdf</span>
          <span>{{ preview || comparedTo?.baseReport ? '导出对比 PDF' : '导出 PDF' }}</span>
        </button>
      </div>
    </div>

    <SuiteNavigation tabs class="max-lg:hidden" />

    <!-- Main 12-Col Layout: Version Timeline (4 cols) + Diff & Score Compare (8 cols) -->
    <main v-if="demo.suiteId === 'checkout' && demo.versions.length === 2" class="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg items-start">
      <!-- Left: Formal Version History List -->
      <aside class="lg:col-span-4 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col gap-gutter-md">
        <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">正式版本记录</h2>
        <div class="flex flex-col gap-gutter-sm">
          <div class="rounded-md bg-light-surface-container-low border-2 border-light-primary p-gutter-md flex flex-col gap-gutter-xs">
            <div class="flex items-center justify-between">
              <span class="px-2.5 py-0.5 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-mono text-mono-sm">V2.0 · 最新</span>
              <span class="font-mono text-mono-sm text-success font-semibold tabular-nums">88.7 分</span>
            </div>
            <div class="font-body text-body-md font-medium text-light-on-surface">采纳 2 条优化建议后复评</div>
            <div class="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">2026-12-02 14:30 · 林薇</div>
          </div>

          <div class="rounded-md bg-light-surface-container-lowest border border-light-outline-variant p-gutter-md flex flex-col gap-gutter-xs hover:border-light-primary">
            <div class="flex items-center justify-between">
              <span class="px-2.5 py-0.5 rounded-full bg-light-surface-container font-mono text-mono-sm text-light-on-surface">V1.0</span>
              <span class="font-mono text-mono-sm text-light-on-surface tabular-nums">82.6 分</span>
            </div>
            <div class="font-body text-body-md font-medium text-light-on-surface">首次需求提取与生成</div>
            <div class="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">2026-12-01 16:20 · 张敏</div>
          </div>
        </div>
      </aside>

      <!-- Right: Version Comparison Panel -->
      <section class="lg:col-span-8 flex flex-col gap-gutter-lg">
        <!-- Score Delta Summary Card -->
        <div class="bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col gap-gutter-md">
          <header class="flex flex-wrap items-center justify-between gap-gutter-sm">
            <div class="flex items-center gap-gutter-sm">
              <span class="px-3 py-1 rounded-full bg-light-surface-container font-mono text-mono-sm">V1.0 (82.6)</span>
              <span class="material-symbols-outlined text-[18px] text-light-on-surface-variant" aria-hidden="true">arrow_forward</span>
              <span class="px-3 py-1 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-mono text-mono-sm">V2.0 (88.7)</span>
            </div>
            <span class="px-3 py-1 rounded-full bg-success-container text-on-success-container font-label text-label-md tabular-nums">综合质量提升 +6.1 分</span>
          </header>

          <div class="grid grid-cols-2 sm:grid-cols-5 gap-gutter-sm pt-gutter-sm">
            <div class="rounded-md bg-light-surface-container-low p-3">
              <div class="font-body text-body-sm text-light-on-surface-variant">需求覆盖率</div>
              <div class="font-headline text-title-md tabular-nums text-light-on-surface">91.7</div>
              <div class="font-mono text-mono-sm text-success tabular-nums">▲ +8.4</div>
            </div>
            <div class="rounded-md bg-light-surface-container-low p-3">
              <div class="font-body text-body-sm text-light-on-surface-variant">完整性</div>
              <div class="font-headline text-title-md tabular-nums text-light-on-surface">88.0</div>
              <div class="font-mono text-mono-sm text-success tabular-nums">▲ +8.0</div>
            </div>
            <div class="rounded-md bg-light-surface-container-low p-3">
              <div class="font-body text-body-sm text-light-on-surface-variant">可追溯性</div>
              <div class="font-headline text-title-md tabular-nums text-light-on-surface">85.0</div>
              <div class="font-mono text-mono-sm text-success tabular-nums">▲ +6.5</div>
            </div>
            <div class="rounded-md bg-light-surface-container-low p-3">
              <div class="font-body text-body-sm text-light-on-surface-variant">规范性</div>
              <div class="font-headline text-title-md tabular-nums text-light-on-surface">86.5</div>
              <div class="font-mono text-mono-sm text-success tabular-nums">▲ +0.5</div>
            </div>
            <div class="rounded-md bg-light-surface-container-low p-3">
              <div class="font-body text-body-sm text-light-on-surface-variant">冗余度</div>
              <div class="font-headline text-title-md tabular-nums text-light-on-surface">92.0</div>
              <div class="font-mono text-mono-sm text-success tabular-nums">▲ +2.0</div>
            </div>
          </div>
        </div>

        <!-- Case-level Diffs -->
        <div class="bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col gap-gutter-md">
          <header class="flex items-center justify-between">
            <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">用例变更明细</h2>
            <span class="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">新增 1 · 修改 1 · 删除 0</span>
          </header>

          <div class="flex flex-col gap-gutter-sm">
            <div class="rounded-md border border-success/30 bg-success-container/30 p-gutter-md flex flex-col gap-1">
              <div class="flex items-center gap-gutter-sm">
                <span class="px-2 py-0.5 rounded-full bg-success text-on-success font-label text-label-md">新增</span>
                <span class="font-mono text-mono-sm text-light-on-surface">TC-049</span>
                <span class="font-body text-body-md font-medium text-light-on-surface">双端并发发起同一笔订单全额退款幂等校验</span>
              </div>
              <p class="font-body text-body-sm text-light-on-surface-variant">关联需求点 REQ-19，补充并发退款锁校验与防重复提交预期结果。</p>
            </div>

            <div class="rounded-md border border-light-outline-variant bg-light-surface-container-low p-gutter-md flex flex-col gap-1">
              <div class="flex items-center gap-gutter-sm">
                <span class="px-2 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-label text-label-md">修改</span>
                <span class="font-mono text-mono-sm text-light-on-surface">TC-022</span>
                <span class="font-body text-body-md font-medium text-light-on-surface">余额不足支付失败提示与状态恢复</span>
              </div>
              <p class="font-body text-body-sm text-light-on-surface-variant">细化预期结果：明确错误码 ERR_PAY_402 及按钮与优惠券锁定保持状态。</p>
            </div>
          </div>
        </div>
      </section>
    </main>
<section v-else class="surface-card"><h2 class="font-headline text-headline-md">正式版本记录</h2>
<p v-if="!demo.versions.length" class="status-note mt-3">暂无正式版本。先生成用例集。</p>
<div v-for="version in [...demo.versions].reverse()" :key="version.id" class="mt-3 flex flex-wrap items-center justify-between gap-gutter-sm rounded-md border border-light-outline-variant p-4">
  <div><p class="font-mono">{{ version.id }} · {{ version.scores ? total(version.scores) + " 分" : "待评估" }}</p><p class="mt-2 text-body-sm">{{ version.source }} · {{ version.time }}</p></div>
  <RouterLink :to="{ name: 'report', query: { version: version.id } }" class="secondary-button">{{ version.report ? "查看报告" : "查看评估状态" }}</RouterLink>
</div>
<p v-if="demo.versions.length === 1" class="status-note mt-3">提交优化后可在此对比两个正式版本。</p>
<div v-if="demo.versions.length > 1" class="mt-gutter-lg grid gap-3 sm:grid-cols-2"><label>比较版本<select v-model="fromVersion" class="form-field"><option v-for="version in demo.versions" :key="version.id">{{ version.id }}</option></select></label><label>目标版本<select v-model="toVersion" class="form-field"><option v-for="version in demo.versions" :key="version.id">{{ version.id }}</option></select></label></div>
<div v-if="comparableScores" class="mt-gutter-md space-y-2"><p v-for="(label, index) in dimensions" :key="label">{{ label }} · {{ comparedFrom.scores[index].toFixed(1) }} → {{ comparedTo.scores[index].toFixed(1) }}</p></div>
<p v-else-if="comparedFrom?.report && comparedTo?.report" class="status-note mt-gutter-md">评分口径不同。打开各版本的报告，按同一规则重评后可比较得分。</p>
<div v-if="comparedFrom && comparedTo && comparedFrom !== comparedTo" class="mt-gutter-lg space-y-gutter-sm">
  <h2 class="font-headline text-title-lg">用例变更明细</h2>
  <p v-if="!differences.length" class="status-note">两个版本的用例内容一致。</p>
  <details v-for="item in differences" :key="item.id" class="rounded-md border border-light-outline-variant p-gutter-md">
    <summary class="cursor-pointer"><span class="mr-2 rounded-full bg-light-secondary-container px-2 py-1 text-label-md">{{ item.label }}</span><span class="font-mono">{{ item.id }}</span> · {{ (item.after || item.before).title }}</summary>
    <div class="mt-3 grid gap-3 md:grid-cols-2">
      <section v-for="[label, test] in [[comparedFrom.id, item.before], [comparedTo.id, item.after]].filter(entry => entry[1])" :key="label" class="rounded-md bg-light-surface p-3">
        <h3 class="mb-2 font-mono">{{ label }}</h3>
        <dl class="space-y-1 text-body-sm"><template v-for="[key, title] in fields" :key="key"><dt class="font-medium">{{ title }}</dt><dd class="whitespace-pre-wrap">{{ test[key] || '—' }}</dd></template></dl>
      </section>
    </div>
  </details>
</div></section>
  </div>
<p v-if="message" role="status" class="status-note mx-auto mt-gutter-md max-w-7xl">{{ message }}</p>
<PrototypeDialog :dialog="dialog" :form="form" @close="closeDialog" @submit="submitDialog" />
</div>
</template>

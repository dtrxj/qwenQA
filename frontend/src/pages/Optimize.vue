<script setup>
import { usePrototype } from '../prototype.js'
import PrototypeDialog from '../components/PrototypeDialog.vue'
const { act, message, dialog, closeDialog, submitDialog, form, demo, filter, report, suggestions, accepted, rejected, preview, pending, filteredSuggestions, refreshSuggestions } = usePrototype('Optimize')
const categories = [['', '全部建议'], ['新增', '新增'], ['修改', '修改'], ['删除', '删除']]
const fields = [['title', '标题'], ['type', '类型'], ['point', '关联需求点'], ['setup', '前置条件'], ['data', '测试数据'], ['steps', '操作步骤'], ['expected', '预期结果']]
function decide(item, value) {
  item.decision = item.decision === value ? '' : value
}
</script>

<template>
<div class="min-h-screen md:min-h-[1024px] bg-light-surface text-light-on-surface font-body">
<div class="screen-container max-w-7xl mx-auto px-page-margin py-gutter-lg flex flex-col gap-gutter-lg">
    <!-- Task Flow Header -->
    <header class="flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="flex items-center gap-gutter-sm">
        <RouterLink :to="{ name: 'report' }" aria-label="返回评估报告" class="w-9 h-9 rounded-full bg-light-surface-container-lowest border border-light-outline-variant flex items-center justify-center text-light-on-surface hover:bg-light-surface-container-low">
          <span class="material-symbols-outlined text-[18px]" aria-hidden="true">arrow_back</span>
        </RouterLink>
        <div>
          <h1 class="font-headline text-headline-md text-light-on-surface" data-design-text-token="headline-md">优化建议与采纳</h1>
          <p class="font-body text-body-sm text-light-on-surface-variant">{{ preview ? '优化依据：V1.0 评估报告（82.6 分）' : '优化依据：' + demo.suite.title + ' · 工作稿评估' + (report ? '（' + report.score.toFixed(1) + ' 分）' : '') }} · 提交已采纳项后复评并保存正式版本</p>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-gutter-sm">
        <div class="inline-flex items-center gap-gutter-sm px-4 py-1.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-label text-label-md tabular-nums">
          <span class="text-success">已采纳 {{ accepted.length }}</span>
          <span class="text-light-outline">·</span>
          <span class="text-light-error">已拒绝 {{ rejected.length }}</span>
          <span class="text-light-outline">·</span>
          <span class="text-light-on-surface-variant">待处理 {{ suggestions.length - accepted.length - rejected.length }}</span>
        </div>
        <button @click="act($event)" :disabled="pending || !accepted.length" data-component-id="button-primary" data-component-type="button" data-component-variant="primary" type="button" class="inline-flex items-center gap-gutter-xs px-5 py-2 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-lg hover:opacity-90 disabled:opacity-50">
          <span class="material-symbols-outlined text-[18px]" aria-hidden="true">check_circle</span>
          <span data-design-text-token="label-lg">提交已采纳项并复评 ({{ accepted.length }})</span>
        </button>
      </div>
    </header>

    <!-- Category Filter Pills -->
    <div class="inline-flex items-center gap-gutter-xs p-1 rounded-full bg-light-surface-container-lowest border border-light-outline-variant self-start">
      <button v-for="[value, label] in categories" :key="label" @click="filter = value" :aria-pressed="filter === value" type="button"
        class="px-4 py-1.5 rounded-full font-label text-label-md"
        :class="filter === value ? 'bg-light-inverse-surface text-light-inverse-on-surface' : 'text-light-on-surface-variant'">
        {{ label }} ({{ suggestions.filter(item => !value || item.label === value).length }})
      </button>
    </div>

    <!-- Suggestion Cards -->
    <main v-if="preview && demo.suiteId === 'checkout'" class="flex flex-col gap-gutter-lg">
      <!-- Suggestion 1: Modify (Accepted) -->
      <article v-show="!filter || filter === suggestions[0].label" class="bg-light-surface-container-lowest rounded-lg border-2 border-success p-gutter-xl shadow-sm flex flex-col gap-gutter-md">
        <header class="flex flex-wrap items-center justify-between gap-gutter-md">
          <div class="flex flex-wrap items-center gap-gutter-sm">
            <span class="px-2.5 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-label text-label-md">修改用例</span>
            <span class="font-mono text-mono-sm text-light-primary">TC-022</span>
            <span class="px-2.5 py-0.5 rounded-full bg-light-surface-container font-label text-label-md text-light-on-surface-variant">关联问题：完整性 · REQ-04</span>
          </div>
          <div class="flex items-center gap-gutter-xs">
            <button type="button" class="secondary-button" :class="suggestions[0].decision === 'accept' ? 'bg-success-container text-on-success-container' : ''" :aria-pressed="suggestions[0].decision === 'accept'" @click="suggestions[0].decision = suggestions[0].decision === 'accept' ? '' : 'accept'">{{ suggestions[0].decision === 'accept' ? '已采纳' : '采纳' }}</button>
            <button type="button" class="secondary-button" :class="suggestions[0].decision === 'reject' ? 'bg-light-error-container text-light-on-error-container' : ''" :aria-pressed="suggestions[0].decision === 'reject'" @click="suggestions[0].decision = suggestions[0].decision === 'reject' ? '' : 'reject'">{{ suggestions[0].decision === 'reject' ? '已拒绝' : '拒绝' }}</button>
          </div>
        </header>

        <p class="font-body text-body-md text-light-on-surface-variant">
          <strong class="text-light-on-surface">变更理由：</strong>补充具体错误码与按钮恢复状态，消除预期结果模糊问题，提升人工执行确定性。
        </p>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-gutter-md">
          <div class="rounded-md bg-light-error-container/40 border border-light-outline-variant p-gutter-md flex flex-col gap-gutter-xs">
            <span class="font-label text-label-md text-light-on-error-container">改动前（V1.0）</span>
            <p class="font-body text-body-sm text-light-on-surface">预期结果：支付失败提示错误。</p>
          </div>
          <div class="rounded-md bg-success-container/50 border border-success/30 p-gutter-md flex flex-col gap-gutter-xs">
            <span class="font-label text-label-md text-on-success-container">建议改动后</span>
            <p class="font-body text-body-sm text-light-on-surface">预期结果：页面顶部提示「银行卡余额不足（ERR_PAY_402）」，支付按钮恢复可点击状态，原订单金额与优惠券锁定保持不变。</p>
          </div>
        </div>
      </article>

      <!-- Suggestion 2: Add (Accepted) -->
      <article v-show="!filter || filter === suggestions[1].label" class="bg-light-surface-container-lowest rounded-lg border-2 border-success p-gutter-xl shadow-sm flex flex-col gap-gutter-md">
        <header class="flex flex-wrap items-center justify-between gap-gutter-md">
          <div class="flex flex-wrap items-center gap-gutter-sm">
            <span class="px-2.5 py-0.5 rounded-full bg-success-container text-on-success-container font-label text-label-md">新增用例</span>
            <span class="font-mono text-mono-sm text-light-primary">TC-049（拟新增）</span>
            <span class="px-2.5 py-0.5 rounded-full bg-light-surface-container font-label text-label-md text-light-on-surface-variant">关联问题：需求覆盖率 · REQ-19</span>
          </div>
          <div class="flex items-center gap-gutter-xs">
            <button type="button" class="secondary-button" :class="suggestions[1].decision === 'accept' ? 'bg-success-container text-on-success-container' : ''" :aria-pressed="suggestions[1].decision === 'accept'" @click="suggestions[1].decision = suggestions[1].decision === 'accept' ? '' : 'accept'">{{ suggestions[1].decision === 'accept' ? '已采纳' : '采纳' }}</button>
            <button type="button" class="secondary-button" :class="suggestions[1].decision === 'reject' ? 'bg-light-error-container text-light-on-error-container' : ''" :aria-pressed="suggestions[1].decision === 'reject'" @click="suggestions[1].decision = suggestions[1].decision === 'reject' ? '' : 'reject'">{{ suggestions[1].decision === 'reject' ? '已拒绝' : '拒绝' }}</button>
          </div>
        </header>

        <p class="font-body text-body-md text-light-on-surface-variant">
          <strong class="text-light-on-surface">新增理由：</strong>补齐 REQ-19「并发退款幂等校验」未覆盖缺口，覆盖双端并发退款场景。
        </p>

        <div class="rounded-md bg-light-surface-container-low border border-light-outline-variant p-gutter-md flex flex-col gap-gutter-xs">
          <div class="font-body text-body-md font-semibold text-light-on-surface">标题：双端并发发起同一笔订单全额退款幂等校验</div>
          <div class="font-body text-body-sm text-light-on-surface-variant">前置条件：已支付订单 ORD-20261202-01（¥128.00），PC 端与移动端同时打开退款确认页。</div>
          <div class="font-body text-body-sm text-light-on-surface-variant">步骤与预期：同时点击「确认退款」，仅一笔请求成功创建退款单，另一笔返回「退款处理中，请勿重复提交」，总退款金额不超过 ¥128.00。</div>
        </div>
      </article>

      <!-- Suggestion 3: Delete (Rejected) -->
      <article v-show="!filter || filter === suggestions[2].label" class="bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col gap-gutter-md">
        <header class="flex flex-wrap items-center justify-between gap-gutter-md">
          <div class="flex flex-wrap items-center gap-gutter-sm">
            <span class="px-2.5 py-0.5 rounded-full bg-light-error-container text-light-on-error-container font-label text-label-md">删除冗余用例</span>
            <span class="font-mono text-mono-sm text-light-primary">TC-031</span>
            <span class="px-2.5 py-0.5 rounded-full bg-light-surface-container font-label text-label-md text-light-on-surface-variant">关联问题：冗余度</span>
          </div>
          <div class="flex items-center gap-gutter-xs">
            <button type="button" class="secondary-button" :class="suggestions[2].decision === 'accept' ? 'bg-success-container text-on-success-container' : ''" :aria-pressed="suggestions[2].decision === 'accept'" @click="suggestions[2].decision = suggestions[2].decision === 'accept' ? '' : 'accept'">{{ suggestions[2].decision === 'accept' ? '已采纳' : '采纳' }}</button>
            <button type="button" class="secondary-button" :class="suggestions[2].decision === 'reject' ? 'bg-light-error-container text-light-on-error-container' : ''" :aria-pressed="suggestions[2].decision === 'reject'" @click="suggestions[2].decision = suggestions[2].decision === 'reject' ? '' : 'reject'">{{ suggestions[2].decision === 'reject' ? '已拒绝' : '拒绝' }}</button>
          </div>
        </header>
        <p class="font-body text-body-md text-light-on-surface-variant">
          <strong class="text-light-on-surface">删除理由：</strong>与 TC-005 均为 15 分钟超时退券验证，建议合并保留一条。
        </p>
      </article>
    </main>
    <main v-else class="flex flex-col gap-gutter-lg">
      <article v-for="item in filteredSuggestions" :key="item.id" class="surface-card" :class="item.decision === 'accept' ? 'border-success' : item.decision === 'reject' ? 'border-light-error' : ''">
        <header class="flex flex-wrap items-center justify-between gap-gutter-sm">
          <div class="flex items-center gap-gutter-sm">
            <span class="rounded-full bg-light-secondary-container px-2 py-1 text-label-md text-light-on-secondary-container">{{ item.label }}</span>
            <span class="font-mono text-mono-sm">{{ item.target || item.id }}</span>
          </div>
          <div class="flex gap-2">
            <button class="secondary-button" :aria-pressed="item.decision === 'accept'" @click="decide(item, 'accept')">{{ item.decision === 'accept' ? '已采纳' : '采纳' }}</button>
            <button class="secondary-button" :aria-pressed="item.decision === 'reject'" @click="decide(item, 'reject')">{{ item.decision === 'reject' ? '已拒绝' : '拒绝' }}</button>
          </div>
        </header>
        <p class="my-gutter-md text-body-sm">{{ item.reason }}</p>
        <div class="grid gap-gutter-md" :class="{ 'md:grid-cols-2': item.before && item.case }">
          <section v-for="[name, test] in [['改动前', item.before], ['建议改动后', item.case]].filter(entry => entry[1])" :key="name" class="rounded-md border border-light-outline-variant bg-light-surface-container-low p-gutter-md">
            <h2 class="mb-2 font-label text-label-lg">{{ name }}</h2>
            <dl class="space-y-2 text-body-sm">
              <template v-for="[key, label] in fields" :key="key"><dt class="font-medium">{{ label }}</dt><dd class="whitespace-pre-wrap">{{ test[key] || '—' }}</dd></template>
            </dl>
          </section>
        </div>
      </article>
      <p v-if="!pending && !message && !filteredSuggestions.length" class="status-note">当前筛选下暂无建议。</p>
      <button v-if="!preview && !pending && message" class="secondary-button self-start" @click="refreshSuggestions">重新生成建议</button>
    </main>
  </div>
<p v-if="message" role="status" class="status-note mx-auto mt-gutter-md max-w-7xl">{{ message }}</p>
<PrototypeDialog :dialog="dialog" :form="form" @close="closeDialog" @submit="submitDialog" />
</div>
</template>

<script setup>
import { usePrototype } from '../prototype.js'
import PrototypeDialog from '../components/PrototypeDialog.vue'
import ProjectHeader from '../components/ProjectHeader.vue'
import SuiteNavigation from '../components/SuiteNavigation.vue'
const { go, message, dialog, closeDialog, submitDialog, form, demo, search, filter, suites, enterSuite, renameSuite } = usePrototype('Suites')
const hasScore = suite => suite.score != null && suite.score !== ''
const filters = [
  ['', '全部', () => demo.suites.length],
  ['scored', '已评估', () => demo.suites.filter(hasScore).length],
  ['pending', '待评估', () => demo.suites.filter(item => !hasScore(item)).length],
]
</script>

<template>
<div class="min-h-screen md:min-h-[1024px] bg-light-surface text-light-on-surface font-body">
<div class="screen-container max-w-7xl mx-auto px-page-margin py-gutter-lg flex flex-col gap-gutter-lg">
    <!-- Shared Project App Shell Header -->
    <ProjectHeader />
    <SuiteNavigation />

    <!-- Page Title & Actions -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="flex items-center gap-gutter-sm">
        <h1 class="font-headline text-headline-lg text-light-on-surface" data-design-text-token="headline-lg">用例集列表</h1>
        <span class="px-3 py-1 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-label text-label-md text-light-on-surface-variant lg:hidden" data-design-text-token="label-md">{{ demo.project?.title }}</span>
      </div>

      <button @click="go('generate')" data-component-id="button-primary" data-component-type="button" data-component-variant="primary" type="button" class="inline-flex items-center gap-gutter-xs px-5 py-2 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-lg hover:opacity-90">
        <span class="material-symbols-outlined text-[18px]" aria-hidden="true">add</span>
        <span data-design-text-token="label-lg">新建用例集</span>
      </button>
    </div>

    <!-- Filter & Search Bar -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="inline-flex items-center gap-gutter-xs p-1 rounded-full bg-light-surface-container-lowest border border-light-outline-variant">
        <button v-for="[value, label, count] in filters" :key="value" @click="filter = value" :aria-pressed="filter === value" type="button"
          class="rounded-full px-4 py-1.5 font-label text-label-md" data-design-text-token="label-md"
          :class="filter === value ? 'bg-light-inverse-surface text-light-inverse-on-surface' : 'text-light-on-surface-variant hover:text-light-on-surface'">{{ label }} ({{ count() }})</button>
      </div>

      <div class="relative w-72">
        <span class="material-symbols-outlined text-[18px] text-light-on-surface-variant absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true">search</span>
        <input v-model="search" type="search" placeholder="按用例集名称筛选..." class="w-full pl-9 pr-4 py-2 rounded-full bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md placeholder:text-light-outline focus:border-light-primary focus:ring-1 focus:ring-light-primary">
      </div>
    </div>

    <p v-if="message" role="status" class="status-note">{{ message }}</p>

    <!-- Test Suites Table -->
    <main data-component-id="table-standard" data-component-type="table" data-component-variant="standard" class="bg-light-surface-container-lowest rounded-lg border border-light-outline-variant overflow-hidden shadow-sm">
      <div class="overflow-x-auto">
        <table class="responsive-table w-full text-left border-collapse">
          <thead>
            <tr class="bg-light-surface-container-low border-b border-light-outline-variant">
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">用例集名称</th>
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">需求点数</th>
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">用例数</th>
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">当前正式版本</th>
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">最新评估状态</th>
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">更新时间</th>
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant text-right" data-design-text-token="label-md">操作</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-light-outline-variant">
<tr v-for="suite in suites" :key="suite.id" class="hover:bg-light-surface-container-low">
              <td class="px-gutter-lg py-4">
                <button type="button" @click="enterSuite(suite, 'cases')" class="text-left font-body text-body-md font-semibold text-light-on-surface hover:underline" data-design-text-token="body-md">{{ suite.title }}</button>
                <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">来源：{{ suite.source }}</div>
              </td>
              <td class="px-gutter-lg py-4 font-mono text-mono-sm tabular-nums text-light-on-surface" data-design-text-token="mono-sm">{{ suite.pointsCount }} 项</td>
              <td class="px-gutter-lg py-4 font-mono text-mono-sm tabular-nums text-light-on-surface" data-design-text-token="mono-sm">{{ suite.caseCount }} 条</td>
              <td class="px-gutter-lg py-4">
                <span class="px-2.5 py-0.5 rounded-full bg-light-surface-container font-mono text-mono-sm text-light-on-surface" data-design-text-token="mono-sm">{{ suite.version }}</span>
              </td>
              <td class="px-gutter-lg py-4">
                <span class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-success-container text-on-success-container font-label text-label-md tabular-nums" data-design-text-token="label-md">{{ hasScore(suite) ? '已评估 · ' + suite.score + ' 分' : '工作稿待评估' }}</span>
              </td>
              <td class="px-gutter-lg py-4 font-mono text-mono-sm tabular-nums text-light-on-surface-variant" data-design-text-token="mono-sm">{{ suite.updated }}</td>
              <td class="px-gutter-lg py-4 text-right">
                <div class="flex flex-wrap justify-end gap-x-3 gap-y-2">
                  <button type="button" @click="renameSuite(suite)" class="whitespace-nowrap font-label text-label-md text-light-on-surface-variant hover:underline" :aria-label="'重命名 ' + suite.title">重命名</button>
                  <button type="button" @click="enterSuite(suite)" class="whitespace-nowrap font-label text-label-md text-light-primary hover:underline" data-design-text-token="label-md">{{ hasScore(suite) ? '查看详情' : '进入评估' }}</button>
                </div>
              </td>
            </tr>
</tbody>
        </table>
      </div>
    <p v-if="!suites.length" class="status-note">{{ demo.suites.length ? "没有匹配的用例集。" : "暂无用例集，点击「新建用例集」录入需求。" }}</p>
    </main>
  </div>
<PrototypeDialog :dialog="dialog" :form="form" @close="closeDialog" @submit="submitDialog" />
</div>
</template>

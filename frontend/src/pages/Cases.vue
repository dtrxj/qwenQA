<script setup>
import { computed } from 'vue'
import { usePrototype } from '../prototype.js'
import PrototypeDialog from '../components/PrototypeDialog.vue'
import ProjectHeader from '../components/ProjectHeader.vue'
import SuiteNavigation from '../components/SuiteNavigation.vue'
const { act, message, dialog, closeDialog, submitDialog, form, demo, points, types, search, typeFilter, pointFilter, cases, editing, editorOpen, chooseCase, report, pending, runEvaluation } = usePrototype('Cases')
const selectedPoint = computed(() => demo.points.find(point => point.id === editing.value.point))
const pointOption = point => point.id + ' · ' + (point.text.length > 28 ? point.text.slice(0, 28) + '…' : point.text)
</script>

<template>
<div class="min-h-screen md:min-h-[1024px] bg-light-surface text-light-on-surface font-body">
<div class="screen-container max-w-7xl mx-auto px-page-margin py-gutter-lg flex flex-col gap-gutter-lg">
    <!-- Shared Project App Shell Header -->
    <ProjectHeader />
    <SuiteNavigation detail />

    <!-- Suite Title & Sub-navigation -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="flex flex-col gap-gutter-xs">
        <div class="flex flex-wrap items-center gap-gutter-sm">
          <h1 v-if="demo.suite" class="font-headline text-headline-lg text-light-on-surface" data-design-text-token="headline-lg">{{ demo.suite?.title }}</h1>
          <span class="px-2.5 py-0.5 rounded-full bg-warning-container text-on-warning-container font-label text-label-md" data-design-text-token="label-md">{{ demo.dirtySuites[demo.suiteId] ? "工作稿已修改 · 待评估" : (demo.suite?.score ? "已评估" : "待评估") }}</span>
          <span class="px-2.5 py-0.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-mono text-mono-sm text-light-on-surface-variant" data-design-text-token="mono-sm">最新正式版 {{ demo.suite?.version || "待生成" }}</span>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-gutter-sm">
        <button @click="act($event)" data-component-id="button-secondary" data-component-type="button" data-component-variant="secondary" type="button" class="inline-flex items-center gap-gutter-xs px-4 py-2 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-label text-label-md text-light-on-surface hover:bg-light-surface-container-low">
          <span class="material-symbols-outlined text-[16px]" aria-hidden="true">download</span>
          <span data-design-text-token="label-md">导出 Excel</span>
        </button>
        <button @click="runEvaluation" :disabled="pending" :aria-busy="pending" data-component-id="button-primary" data-component-type="button" data-component-variant="primary" type="button" class="inline-flex items-center gap-gutter-xs px-5 py-2 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-md hover:opacity-90 disabled:cursor-wait disabled:opacity-70">
          <span class="material-symbols-outlined text-[16px]" aria-hidden="true">analytics</span>
          <span data-design-text-token="label-md">{{ pending ? '正在处理…' : '发起工作稿评估' }}</span>
        </button>
      </div>
    </div>

    <p v-if="message" role="status" class="status-note">{{ message }}</p>

    <!-- Suite Sub-Tabs -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md">
      <SuiteNavigation tabs :count="demo.suiteId === 'checkout' && !search && !typeFilter && !pointFilter ? demo.suite?.caseCount : cases.length" />

      <div class="flex flex-wrap items-center gap-gutter-sm">
        <input v-model="search" type="search" placeholder="按编号或标题搜索..." class="h-9 px-3.5 py-1.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-body text-body-sm focus:border-light-primary focus:ring-1 focus:ring-light-primary">
        <div class="relative w-28 max-w-full">
          <select v-model="typeFilter" aria-label="按测试类型筛选" class="filter-select">
            <option value="">全部类型</option>
            <option v-for="type in types" :key="type" :value="type">{{ type }}测试</option>
          </select>
          <span class="material-symbols-outlined pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 text-[16px] text-light-on-surface-variant" aria-hidden="true">expand_more</span>
        </div>
        <div class="relative w-36 max-w-full">
          <select v-model="pointFilter" aria-label="按需求点筛选" class="filter-select">
            <option value="">全部需求点</option>
            <option v-for="point in demo.points" :key="point.id" :value="point.id">{{ pointOption(point) }}</option>
          </select>
          <span class="material-symbols-outlined pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 text-[16px] text-light-on-surface-variant" aria-hidden="true">expand_more</span>
        </div>
        <button @click="act($event)" type="button" class="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-label text-label-md text-light-on-surface hover:bg-light-surface-container-low">
          <span class="material-symbols-outlined text-[16px]" aria-hidden="true">add</span>
          <span>新增用例</span>
        </button>
      </div>
    </div>

    <!-- Split Layout: Test Case Table (7 cols) + Inline Edit Drawer (5 cols) -->
    <main class="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg items-start">
      <div class="lg:col-span-7 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant overflow-hidden shadow-sm">
        <table class="responsive-table w-full text-left border-collapse md:table-fixed">
          <thead>
            <tr class="bg-light-surface-container-low border-b border-light-outline-variant">
              <th scope="col" class="w-24 whitespace-nowrap px-gutter-md py-3 font-label text-label-md text-light-on-surface-variant">编号</th>
              <th scope="col" class="px-gutter-md py-3 font-label text-label-md text-light-on-surface-variant">用例标题</th>
              <th scope="col" class="w-20 whitespace-nowrap px-gutter-sm py-3 font-label text-label-md text-light-on-surface-variant">类型</th>
              <th scope="col" class="w-24 whitespace-nowrap px-gutter-sm py-3 font-label text-label-md text-light-on-surface-variant">需求点</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-light-outline-variant">
<tr v-for="test in cases" :key="test.id" tabindex="0" :aria-selected="editing.id === test.id" @click="chooseCase(test)" @keydown.enter="chooseCase(test)" :class="{ 'bg-light-secondary-container/40': editing.id === test.id }" class="hover:bg-light-surface-container-low">
              <td class="whitespace-nowrap px-gutter-md py-3.5 font-mono text-mono-sm text-light-on-surface-variant">{{ test.id }}</td>
              <td class="break-words px-gutter-md py-3.5 font-body text-body-md text-light-on-surface">{{ test.title }}</td>
              <td class="whitespace-nowrap px-gutter-sm py-3.5"><span class="inline-flex whitespace-nowrap px-2 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-label text-label-md">{{ test.type }}</span></td>
              <td class="whitespace-nowrap px-gutter-sm py-3.5 font-mono text-mono-sm text-light-primary">{{ test.point || "待关联" }}</td>
            </tr>
</tbody>
        </table><p v-if="!cases.length" class="status-note">没有可显示的用例。可清除筛选或新增用例。</p>
      </div>

      <!-- Right Side Detail & Edit Drawer -->
      <aside :class="{ 'hidden lg:flex': !editorOpen }" aria-label="用例详情编辑" class="lg:col-span-5 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col gap-gutter-md">
        <header class="flex items-center justify-between pb-gutter-sm border-b border-light-outline-variant">
          <div class="flex items-center gap-gutter-sm">
            <span class="px-2.5 py-0.5 rounded-sm bg-light-secondary-container text-light-on-secondary-container font-mono text-mono-sm">{{ editing.id || "新增" }}</span>
            <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">用例详情与编辑</h2>
          </div>
          <button @click="act($event)" type="button" class="font-label text-label-md text-light-error hover:underline">删除用例</button>
        </header>

        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface">用例标题</span>
          <input type="text" v-model="editing.title" class="w-full px-3 py-2 rounded-md bg-light-surface-container-lowest border border-light-outline-variant font-body text-body-md">
        </label>

        <div class="grid gap-gutter-md sm:grid-cols-2">
          <label class="flex min-w-0 flex-col gap-gutter-xs">
            <span class="font-label text-label-md text-light-on-surface">测试类型</span>
            <span class="relative block">
              <select v-model="editing.type" class="edit-select">
                <option v-for="type in types" :key="type" :value="type">{{ type }}测试</option>
              </select>
              <span class="material-symbols-outlined pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[18px] text-light-on-surface-variant" aria-hidden="true">expand_more</span>
            </span>
          </label>
          <label class="flex min-w-0 flex-col gap-gutter-xs">
            <span class="font-label text-label-md text-light-on-surface">关联需求点</span>
            <span class="relative block">
              <select v-model="editing.point" class="edit-select" :aria-describedby="selectedPoint ? 'selected-requirement' : undefined">
                <option value="">选择需求点</option>
                <option v-for="point in demo.points" :key="point.id" :value="point.id">{{ pointOption(point) }}</option>
              </select>
              <span class="material-symbols-outlined pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[18px] text-light-on-surface-variant" aria-hidden="true">expand_more</span>
            </span>
          </label>
          <p v-if="selectedPoint" id="selected-requirement" class="break-words rounded-md bg-light-surface-container-low px-3 py-2 text-body-sm text-light-on-surface-variant sm:col-span-2">
            <span class="mr-2 font-mono text-light-primary">{{ selectedPoint.id }}</span>{{ selectedPoint.text }}
          </p>
        </div>

        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface">前置条件</span>
          <input type="text" v-model="editing.setup" class="w-full px-3 py-2 rounded-md bg-light-surface-container-lowest border border-light-outline-variant font-body text-body-sm">
        </label>

        <label class="flex flex-col gap-gutter-xs"><span class="text-label-md">测试数据</span><input v-model="editing.data" type="text" class="form-field"></label>
        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface">操作步骤</span>
          <textarea v-model="editing.steps" rows="5" class="w-full resize-y px-3 py-2 rounded-md bg-light-surface-container-lowest border border-light-outline-variant font-body text-body-sm"></textarea>
        </label>

        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface">预期结果</span>
          <textarea v-model="editing.expected" rows="4" class="w-full resize-y px-3 py-2 rounded-md bg-light-surface-container-lowest border border-light-outline-variant font-body text-body-sm"></textarea>
        </label>

        <footer class="flex items-center justify-end gap-gutter-sm pt-gutter-sm border-t border-light-outline-variant">
          <button @click="act($event)" type="button" class="px-4 py-2 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-label text-label-md text-light-on-surface">放弃修改</button>
          <button @click="act($event)" type="button" class="px-5 py-2 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-md hover:opacity-90">保存至工作稿</button>
        </footer>
      </aside>
    </main>
  </div>
<PrototypeDialog :dialog="dialog" :form="form" @close="closeDialog" @submit="submitDialog" />
</div>
</template>

<script setup>
import { usePrototype } from '../prototype.js'
import PrototypeDialog from '../components/PrototypeDialog.vue'
import ProjectHeader from '../components/ProjectHeader.vue'
const { act, message, dialog, closeDialog, submitDialog, form, search, projects, suites, cases, enterProject } = usePrototype('Projects')
</script>

<template>
<div class="min-h-screen md:min-h-[1024px] bg-light-surface text-light-on-surface font-body">
<div class="screen-container max-w-7xl mx-auto px-page-margin py-gutter-lg flex flex-col gap-gutter-xl">
    <!-- Top Global Bar -->
    <ProjectHeader projects />

    <!-- Page Title & Actions -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="flex items-center gap-gutter-sm">
        <h1 class="font-headline text-headline-lg text-light-on-surface" data-design-text-token="headline-lg">项目列表</h1>
        <span class="px-3 py-1 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-label text-label-md text-light-on-surface-variant tabular-nums" data-design-text-token="label-md">共 {{ projects.length }} 个可访问项目</span>
      </div>

      <div class="flex flex-wrap items-center gap-gutter-sm">
        <div class="relative">
          <span class="material-symbols-outlined text-[18px] text-light-on-surface-variant absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true">search</span>
          <input v-model="search" type="search" placeholder="搜索项目名称或简介..." class="pl-9 pr-4 py-2 rounded-full bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md placeholder:text-light-outline focus:border-light-primary focus:ring-1 focus:ring-light-primary">
        </div>
        <button @click="act($event)" data-component-id="button-primary" data-component-type="button" data-component-variant="primary" type="button" class="inline-flex items-center gap-gutter-xs px-5 py-2 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-lg hover:opacity-90 transition-colors duration-state-change">
          <span class="material-symbols-outlined text-[18px]" aria-hidden="true">add</span>
          <span data-design-text-token="label-lg">创建项目</span>
        </button>
      </div>
    </div>

    <!-- Project Cards Grid -->
    <main class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-lg items-stretch">
      <!-- Project 1 -->
      <article v-for="project in projects" :key="project.id" data-component-id="card-action" data-component-type="card" data-component-variant="action" class="bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col justify-between gap-gutter-md hover:border-light-primary transition-colors duration-state-change">
        <div class="flex flex-col gap-gutter-sm">
          <div class="flex items-start justify-between gap-gutter-sm">
            <span class="px-2.5 py-1 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-md" data-design-text-token="label-md">{{ project.role }}</span>
            <span class="font-mono text-mono-sm text-light-on-surface-variant tabular-nums" data-design-text-token="mono-sm">{{ project.updated }}</span>
          </div>
          <h2 class="font-title text-title-lg text-light-on-surface" data-design-text-token="title-lg">{{ project.title }}</h2>
          <p class="font-body text-body-md text-light-on-surface-variant text-pretty" data-design-text-token="body-md">{{ project.description }}</p>
        </div>
        <div class="flex flex-col gap-gutter-md pt-gutter-md border-t border-light-outline-variant">
          <div class="grid grid-cols-3 gap-gutter-sm text-center">
            <div class="bg-light-surface-container-low rounded-md p-2">
              <div class="font-headline text-title-md tabular-nums text-light-on-surface" data-design-text-token="title-md">{{ project.suites }}</div>
              <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">用例集</div>
            </div>
            <div class="bg-light-surface-container-low rounded-md p-2">
              <div class="font-headline text-title-md tabular-nums text-light-on-surface" data-design-text-token="title-md">{{ project.cases }}</div>
              <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">正式用例</div>
            </div>
            <div class="bg-light-surface-container-low rounded-md p-2">
              <div class="font-headline text-title-md tabular-nums text-success" data-design-text-token="title-md">{{ project.score ?? '待评估' }}</div>
              <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">最新均分</div>
            </div>
          </div>
          <footer class="flex items-center justify-between">
            <span class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">{{ project.members }} 名成员</span>
            <button type="button" @click="enterProject(project.id)" class="inline-flex items-center gap-1 font-label text-label-lg text-light-primary hover:underline" data-design-text-token="label-lg">
              <span>进入项目</span>
              <span class="material-symbols-outlined text-[16px]" aria-hidden="true">arrow_forward</span>
            </button>
          </footer>
        </div>
      </article>
    <p v-if="!projects.length" class="status-note md:col-span-2 lg:col-span-3">暂无符合条件的项目。<button class="ml-3 text-light-primary" @click="search = ''">清除筛选</button></p>
    </main>
  </div>
<p v-if="message" role="status" class="status-note mx-auto mt-gutter-md max-w-7xl">{{ message }}</p>
<PrototypeDialog :dialog="dialog" :form="form" @close="closeDialog" @submit="submitDialog" />
</div>
</template>

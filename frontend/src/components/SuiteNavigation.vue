<script setup>
import { useRoute } from 'vue-router'
import { demo } from '../demo.js'

defineProps({ tabs: Boolean, detail: Boolean, count: Number })
const route = useRoute()
const pages = [['用例列表', 'cases'], ['质量评估', 'report'], ['历史版本', 'versions']]
</script>

<template>
  <nav v-if="tabs" aria-label="用例集内导航" class="inline-flex flex-wrap items-center gap-gutter-xs self-start rounded-full border border-light-outline-variant bg-light-surface-container-lowest p-1">
    <RouterLink v-for="[label, name] in pages" :key="name" :to="{ name }"
      :aria-current="route.name === name ? 'page' : undefined"
      class="whitespace-nowrap rounded-full px-4 py-1.5 font-label text-label-md"
      :class="route.name === name ? 'bg-light-inverse-surface text-light-inverse-on-surface' : 'text-light-on-surface-variant hover:text-light-on-surface'">
      {{ label }}{{ name === 'cases' && count != null ? ' (' + count + ')' : '' }}
    </RouterLink>
  </nav>
  <div v-else class="hidden flex-wrap items-center gap-gutter-sm lg:flex">
    <RouterLink v-if="detail" :to="{ name: 'suites' }" class="secondary-button text-label-md">
      <span class="material-symbols-outlined text-[16px]" aria-hidden="true">chevron_left</span>
      返回用例集列表
    </RouterLink>
    <nav aria-label="面包屑" class="flex flex-wrap items-center gap-1.5 text-body-sm text-light-on-surface-variant">
      <template v-if="!detail">
        <RouterLink :to="{ name: 'projects' }" class="hover:underline">项目列表</RouterLink>
        <span aria-hidden="true">/</span>
      </template>
      <RouterLink :to="{ name: 'dashboard' }" class="break-all hover:underline">{{ demo.project?.title }}</RouterLink>
      <span aria-hidden="true">/</span>
      <template v-if="detail">
        <RouterLink :to="{ name: 'suites' }" class="hover:underline">用例集</RouterLink>
        <span aria-hidden="true">/</span>
        <span class="break-all font-medium text-light-on-surface">{{ demo.suite?.title }}</span>
      </template>
      <span v-else aria-current="page" class="font-medium text-light-on-surface">用例集</span>
    </nav>
  </div>
</template>

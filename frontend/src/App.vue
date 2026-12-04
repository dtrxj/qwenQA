<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import ProjectHeader from './components/ProjectHeader.vue'

const route = useRoute()
const inProject = computed(() => route.name && !['login', 'projects'].includes(route.name))
</script>

<template>
  <div :class="{ 'lg:flex lg:min-h-screen': inProject }">
    <ProjectHeader v-if="inProject" sidebar />
    <div class="min-w-0 flex-1">
      <RouterView />
    </div>
  </div>
</template>

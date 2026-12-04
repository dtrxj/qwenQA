<script setup>
import { onMounted, ref } from 'vue'

defineProps({ title: { type: String, required: true } })
const emit = defineEmits(['close'])
const dialog = ref()
onMounted(() => dialog.value.showModal())
</script>

<template>
  <dialog ref="dialog" aria-labelledby="dialog-title" class="stitch-dialog" @cancel.prevent="emit('close')">
    <header class="mb-gutter-md flex items-center justify-between gap-gutter-md">
      <h2 id="dialog-title" class="font-headline text-headline-md">{{ title }}</h2>
      <button type="button" class="icon-button" aria-label="关闭" @click="emit('close')">
        <span class="material-symbols-outlined text-[18px]" aria-hidden="true">close</span>
      </button>
    </header>
    <slot />
  </dialog>
</template>

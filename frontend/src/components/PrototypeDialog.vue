<script setup>
import UiDialog from './UiDialog.vue'

defineProps({ dialog: Object, form: { type: Object, required: true } })
const emit = defineEmits(['close', 'submit'])
</script>

<template>
  <UiDialog v-if="dialog" :title="dialog.title" @close="emit('close')">
    <form class="grid gap-gutter-md" @submit.prevent="emit('submit')">
      <p v-if="dialog.error" role="alert" class="text-light-error text-body-sm">{{ dialog.error }}</p>
      <p v-if="dialog.description" class="text-body-sm text-light-on-surface-variant">{{ dialog.description }}</p>
      <label v-for="field in dialog.fields" :key="field.key" class="grid gap-1 text-label-md">
        {{ field.label }}
        <textarea v-if="field.multiline" v-model="form[field.key]" :required="field.required" class="form-field" rows="5"></textarea>
        <input v-else-if="field.type === 'file'" type="file" :accept="field.accept" required class="form-field" @change="form[field.key] = $event.target.files[0]">
        <input v-else v-model="form[field.key]" :required="field.required" class="form-field">
      </label>
      <button type="submit" class="primary-button justify-self-end" :disabled="dialog.busy">{{ dialog.busy ? '处理中…' : dialog.action }}</button>
    </form>
  </UiDialog>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { live, loadHealth, preview } from '../api.js'
import { usePrototype } from '../prototype.js'
import PrototypeDialog from '../components/PrototypeDialog.vue'
const { act, authTab, showPassword, submitLogin, submitRegister, message, dialog, closeDialog, submitDialog, form, pending } = usePrototype('Auth')
const registration = computed(() => preview ? 'open' : live.registration)
const canRegister = computed(() => ['open', 'invite'].includes(registration.value))
const minimum = computed(() => preview ? 8 : live.registrationMinPasswordLength)
onMounted(() => {
  if (!preview) loadHealth().catch(() => {})
})
</script>

<template>
<div class="min-h-screen md:min-h-[1024px] bg-light-surface text-light-on-surface font-body flex flex-col justify-between p-gutter-xl">
<!-- Minimal Brand Header -->
  <header class="w-full max-w-6xl mx-auto flex items-center justify-between py-gutter-sm">
    <div class="flex items-center gap-gutter-sm">
      <div class="w-9 h-9 rounded-md bg-warning flex items-center justify-center text-on-warning shadow-sm">
        <span class="material-symbols-outlined text-[20px]" aria-hidden="true">fact_check</span>
      </div>
      <span class="font-headline text-title-lg text-light-on-surface" data-design-text-token="title-lg">QwenQA</span>
    </div>
    <span class="font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">基于 Qwen 的 Web 测试用例生成与质量评估系统</span>
  </header>

  <!-- Centered Auth Card -->
  <main class="w-full max-w-md mx-auto my-auto py-gutter-xl">
    <div class="bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-section shadow-sm flex flex-col gap-gutter-xl">
      <div class="flex flex-col gap-gutter-xs text-center">
        <h1 class="font-headline text-headline-md text-light-on-surface" data-design-text-token="headline-md">欢迎使用 QwenQA</h1>
        <p class="font-body text-body-md text-light-on-surface-variant" data-design-text-token="body-md">登录后管理测试项目与五维质量评估</p>
      </div>

      <!-- Segmented Auth Mode Tabs (P01 登录 / P02 注册) -->
      <div data-component-id="tabs-horizontal" data-component-type="tabs" data-component-variant="horizontal">
        <div role="tablist" aria-label="账号操作" class="grid p-1 rounded-full bg-light-surface-container border border-light-outline-variant" :class="canRegister ? 'grid-cols-2' : 'grid-cols-1'">
          <button @click="act($event)" role="tab" id="tab-login" :aria-selected="authTab === 'login'" aria-controls="panel-login" :class="authTab === 'login' ? 'bg-light-inverse-surface text-light-inverse-on-surface' : 'text-light-on-surface-variant hover:text-light-on-surface'" class="py-2 rounded-full font-label text-label-lg transition-colors duration-state-change">
            <span data-design-text-token="label-lg">登录</span>
          </button>
          <button v-if="canRegister" @click="act($event)" role="tab" id="tab-register" :aria-selected="authTab === 'register'" aria-controls="panel-register" :class="authTab === 'register' ? 'bg-light-inverse-surface text-light-inverse-on-surface' : 'text-light-on-surface-variant hover:text-light-on-surface'" class="py-2 rounded-full font-label text-label-lg transition-colors duration-state-change">
            <span data-design-text-token="label-lg">注册账号</span>
          </button>
        </div>
      </div>

      <!-- P01 Login Panel -->
      <form v-show="authTab === 'login'" id="panel-login" role="tabpanel" aria-labelledby="tab-login" class="flex flex-col gap-gutter-md" @submit.prevent="submitLogin">
        <label data-component-id="input-field-text" data-component-type="input-field" data-component-variant="text" class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">账号标识</span>
          <input required type="text" autocomplete="username" placeholder="请输入邮箱或工号，例如 lin.wei@company.cn" class="w-full px-3.5 py-2.5 rounded-md bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md placeholder:text-light-outline focus:border-light-primary focus:ring-1 focus:ring-light-primary">
        </label>

        <label data-component-id="input-field-password" data-component-type="input-field" data-component-variant="password" class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">登录密码</span>
          <div class="relative flex items-center">
            <input required id="login-pwd" autocomplete="current-password" :type="showPassword ? 'text' : 'password'" placeholder="请输入密码" class="w-full px-3.5 py-2.5 pr-10 rounded-md bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md placeholder:text-light-outline focus:border-light-primary focus:ring-1 focus:ring-light-primary">
            <button @click="act($event)" type="button" aria-label="切换密码可见性" class="absolute right-3 text-light-on-surface-variant hover:text-light-on-surface">
              <span class="material-symbols-outlined text-[18px]" aria-hidden="true">{{ showPassword ? 'visibility_off' : 'visibility' }}</span>
            </button>
          </div>
        </label>

        <button :disabled="pending" data-component-id="button-primary" data-component-type="button" data-component-variant="primary" type="submit" class="mt-2 w-full inline-flex items-center justify-center gap-gutter-sm px-5 py-2.5 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-lg hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary transition-colors duration-state-change disabled:opacity-50">
          <span data-design-text-token="label-lg">登录并进入项目列表</span>
        </button>

        <p class="font-body text-body-sm text-light-on-surface-variant text-center" data-design-text-token="body-sm">
          会话到期重新登录后将自动核验权限并返回原页面
        </p>
      </form>

      <!-- P02 Register Panel -->
      <form v-if="canRegister" v-show="authTab === 'register'" id="panel-register" role="tabpanel" aria-labelledby="tab-register" class="flex flex-col gap-gutter-md" @submit.prevent="submitRegister">
        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">账号标识（必填）</span>
          <input required type="text" placeholder="用于登录与项目成员添加，如 zhang.min@company.cn" class="w-full px-3.5 py-2.5 rounded-md bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md placeholder:text-light-outline focus:border-light-primary focus:ring-1 focus:ring-light-primary">
        </label>

        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">显示名称（必填）</span>
          <input required type="text" placeholder="例如：张敏（高级测试工程师）" class="w-full px-3.5 py-2.5 rounded-md bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md placeholder:text-light-outline focus:border-light-primary focus:ring-1 focus:ring-light-primary">
        </label>

        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">设置密码</span>
          <input required type="password" autocomplete="new-password" :placeholder="'至少 ' + minimum + ' 个字符'" class="w-full px-3.5 py-2.5 rounded-md bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md placeholder:text-light-outline focus:border-light-primary focus:ring-1 focus:ring-light-primary">
        </label>

        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">确认密码</span>
          <input required type="password" autocomplete="new-password" placeholder="请再次输入密码" class="w-full px-3.5 py-2.5 rounded-md bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md placeholder:text-light-outline focus:border-light-primary focus:ring-1 focus:ring-light-primary">
        </label>
        <label v-if="registration === 'invite'" class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface">邀请码</span>
          <input required type="password" autocomplete="off" maxlength="256" placeholder="输入管理员提供的邀请码" class="form-field">
        </label>

        <button :disabled="pending" data-component-id="button-primary" data-component-type="button" data-component-variant="primary" type="submit" class="mt-2 w-full inline-flex items-center justify-center gap-gutter-sm px-5 py-2.5 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-lg hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary transition-colors duration-state-change disabled:opacity-50">
          <span data-design-text-token="label-lg">创建账号并前往登录</span>
        </button>
      </form>
    </div>
  </main>

  <footer class="w-full max-w-6xl mx-auto text-center py-gutter-sm">
    <p class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">QwenQA V1.0 · Vue 3 + 百炼 Qwen 结构化测试评估工作台</p>
  </footer>
<p v-if="message" role="status" class="status-note mx-auto mt-gutter-md w-full max-w-md">{{ message }}</p>
<PrototypeDialog :dialog="dialog" :form="form" @close="closeDialog" @submit="submitDialog" />
</div>
</template>

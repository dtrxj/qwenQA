<script setup>
import { usePrototype } from '../prototype.js'
import { SUITE_NAME_LIMIT } from '../demo.js'
import PrototypeDialog from '../components/PrototypeDialog.vue'
const { act, message, dialog, closeDialog, submitDialog, form, demo, points, testTypes, suiteName, sourceName, sourceText, pasteRequirements, selectFile, editPoint, generate, generatedCases, pending, preview, live } = usePrototype('Generate')
const availableTypes = ['功能', '边界', '异常', '安全', '性能']
</script>

<template>
<div class="min-h-screen md:min-h-[1024px] bg-light-surface text-light-on-surface font-body">
<div class="screen-container max-w-7xl mx-auto px-page-margin py-gutter-lg flex flex-col gap-gutter-lg">
    <!-- Task Flow Header (Back + Title + Stepper) -->
    <header class="flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="flex items-center gap-gutter-sm">
        <RouterLink :to="{ name: 'suites' }" aria-label="返回用例集列表" class="w-9 h-9 rounded-full bg-light-surface-container-lowest border border-light-outline-variant flex items-center justify-center text-light-on-surface hover:bg-light-surface-container-low">
          <span class="material-symbols-outlined text-[18px]" aria-hidden="true">arrow_back</span>
        </RouterLink>
        <div>
          <h1 class="font-headline text-headline-md text-light-on-surface" data-design-text-token="headline-md">新建用例集 · 需求录入与生成</h1>
          <p class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">所属项目：{{ demo.project.title }}</p>
        </div>
      </div>

      <!-- 4-Step Progress Indicator -->
      <nav aria-label="生成步骤" class="flex items-center gap-gutter-xs p-1 rounded-full bg-light-surface-container-lowest border border-light-outline-variant">
        <span class="px-3.5 py-1 rounded-full bg-success-container text-on-success-container font-label text-label-md" data-design-text-token="label-md">1. 录入需求 ✓</span>
        <span class="px-3.5 py-1 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-md" data-design-text-token="label-md">2. 确认需求点</span>
        <span class="px-3.5 py-1 rounded-full text-light-on-surface-variant font-label text-label-md" data-design-text-token="label-md">3. 选择测试类型</span>
        <span class="px-3.5 py-1 rounded-full text-light-on-surface-variant font-label text-label-md" data-design-text-token="label-md">4. 生成 V1.0</span>
      </nav>
    </header>

    <!-- Main 2-Column Workspace -->
    <main class="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg items-start">
      <!-- Left: Raw Requirement Input & Parsed Preview (5 cols) -->
      <section class="lg:col-span-5 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col gap-gutter-md">
        <header class="flex items-center justify-between">
          <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">原始需求输入</h2>
          <span class="px-2.5 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-label text-label-md" data-design-text-token="label-md">支持文本 / .docx / PDF</span>
        </header>
        <p v-if="!preview && live.mode === 'cloud'" class="text-body-sm text-light-on-surface-variant">
          提取需求点、生成和评估时，相关文本会发送给阿里云百炼。请先移除密码、密钥及敏感个人信息。
        </p>

        <label class="flex flex-col gap-gutter-xs">
          <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">用例集名称</span>
          <input type="text" v-model="suiteName" aria-describedby="suite-name-hint" class="w-full px-3.5 py-2 rounded-md bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md focus:border-light-primary focus:ring-1 focus:ring-light-primary">
          <span id="suite-name-hint" class="text-body-sm text-light-on-surface-variant">最多 {{ SUITE_NAME_LIMIT }} 个字符</span>
        </label>

        <!-- Uploaded File Card -->
        <div class="rounded-md bg-light-surface-container-low border border-light-outline-variant p-gutter-md flex items-center justify-between gap-gutter-sm">
          <div class="flex items-center gap-gutter-sm">
            <span class="material-symbols-outlined text-[22px] text-light-primary" aria-hidden="true">description</span>
            <div>
              <div class="font-body text-body-md font-medium text-light-on-surface" data-design-text-token="body-md">{{ sourceName || '选择需求文件' }}</div>
              <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">{{ sourceText ? '已录入 ' + sourceText.length + ' 字' : '支持上传 Word、文字版 PDF 或粘贴文本' }}</div>
            </div>
          </div>
          <div class="flex flex-wrap gap-gutter-xs"><button @click="selectFile" type="button" class="font-label text-label-md text-light-primary hover:underline" data-design-text-token="label-md">{{ sourceName ? '更换文件' : '上传文件' }}</button><button type="button" class="secondary-button" @click="pasteRequirements">粘贴文本</button></div>
        </div>

        <!-- Extracted Raw Text Preview -->
        <div class="flex flex-col gap-gutter-xs">
          <div class="flex items-center justify-between">
            <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">提取文本预览</span>
            <button @click="act($event)" type="button" class="font-label text-label-md text-light-on-surface-variant hover:text-light-on-surface" data-design-text-token="label-md">重新提取需求点</button>
          </div>
          <p v-if="sourceText" class="whitespace-pre-wrap text-body-sm">{{ sourceText }}</p>
          <div v-else-if="sourceName === '收银台需求规格说明书_v2.4.docx'" class="rounded-md bg-light-surface-container-low border border-light-outline-variant p-gutter-md font-body text-body-sm text-light-on-surface-variant max-h-64 overflow-y-auto flex flex-col gap-gutter-sm">
            <p>1. 用户在收银台提交订单时，支持余额与银行卡组合扣款；当余额不足以支付全额时，自动计算差额并引导银行卡支付。</p>
            <p>2. 优惠券仅限实付金额满 100 元可用，不可与限时立减叠加；订单取消或超时未支付（15 分钟）需自动退还已锁定优惠券。</p>
            <p>3. 支付回调出现网络超时或重复通知时，服务端须保证幂等处理，不得重复扣款或重复发券。</p>
          </div>
        </div>
      </section>

      <!-- Right: Qwen Extracted Requirement Points + Test Types + Generate CTA (7 cols) -->
      <section class="lg:col-span-7 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col gap-gutter-lg">
        <header class="flex flex-wrap items-center justify-between gap-gutter-sm">
          <div class="flex items-center gap-gutter-sm">
            <span class="material-symbols-outlined text-[20px] text-light-primary" aria-hidden="true">auto_awesome</span>
            <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">Qwen 提取的需求点（可编辑或增删）</h2>
          </div>
          <button @click="act($event)" type="button" class="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-light-surface-container-low border border-light-outline-variant font-label text-label-md text-light-on-surface hover:bg-light-surface-container" data-design-text-token="label-md">
            <span class="material-symbols-outlined text-[16px]" aria-hidden="true">add</span>
            <span>手动补充需求点</span>
          </button>
        </header>

        <!-- Requirement Items List -->
        <div class="flex flex-col gap-gutter-sm">
          <div v-for="point in points" :key="point.id" class="rounded-md border border-light-outline-variant p-gutter-md flex items-start justify-between gap-gutter-md hover:border-light-primary">
            <div class="flex items-start gap-gutter-sm">
              <span class="px-2 py-0.5 rounded-sm bg-light-secondary-container text-light-on-secondary-container font-mono text-mono-sm shrink-0" data-design-text-token="mono-sm">{{ point.id }}</span>
              <p class="font-body text-body-md text-light-on-surface" data-design-text-token="body-md">{{ point.text }}</p>
            </div>
            <div class="flex items-center gap-gutter-xs shrink-0">
              <button @click="editPoint(point)" type="button" :aria-label="'编辑 ' + point.id" class="p-1 text-light-on-surface-variant hover:text-light-primary"><span class="material-symbols-outlined text-[18px]" aria-hidden="true">edit</span></button>
              <button @click="points = points.filter(item => item.id !== point.id)" type="button" :aria-label="'删除 ' + point.id" class="p-1 text-light-on-surface-variant hover:text-light-error"><span class="material-symbols-outlined text-[18px]" aria-hidden="true">delete</span></button>
            </div>
          </div>
          <p v-if="!points.length" class="status-note">录入需求后可提取需求点，或手动补充。</p>
        </div>

        <!-- Step 3: Confirm Test Types -->
        <div class="pt-gutter-md border-t border-light-outline-variant flex flex-col gap-gutter-sm">
          <div class="flex items-center justify-between">
            <h3 class="font-title text-title-sm text-light-on-surface" data-design-text-token="title-sm">确认本次生成的测试类型</h3>
          </div>
          <div class="flex flex-wrap gap-gutter-sm">
            <label v-for="type in availableTypes" :key="type"
              class="inline-flex items-center gap-2 px-3.5 py-2 rounded-full border font-label text-label-md cursor-pointer"
              :class="testTypes.includes(type) ? 'border-transparent bg-light-inverse-surface text-light-inverse-on-surface' : 'bg-light-surface-container-low border-light-outline-variant text-light-on-surface'">
              <input v-model="testTypes" type="checkbox" :value="type" class="rounded border-light-outline text-light-primary focus:ring-0">
              <span>{{ type }}测试</span>
            </label>
          </div>
        </div>

        <!-- Submit Footer -->
        <footer class="flex flex-wrap items-center justify-between gap-gutter-sm pt-gutter-md border-t border-light-outline-variant">
          <div class="min-w-0 flex-1 basis-52">
            <span class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">已确认 {{ points.length }} 个有效需求点 · 将生成首个正式版本 V1.0</span>
            <p id="generation-feedback" role="status" aria-atomic="true" class="font-body text-body-sm" :class="pending ? 'text-light-primary' : 'text-light-on-surface'">{{ message }}</p>
          </div>
          <button @click="generate" :disabled="pending" :aria-busy="pending" aria-describedby="generation-feedback" data-component-id="button-primary" data-component-type="button" data-component-variant="primary" type="button" class="inline-flex shrink-0 items-center gap-gutter-xs px-6 py-2.5 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-lg hover:opacity-90 disabled:cursor-wait disabled:opacity-70">
            <span class="material-symbols-outlined text-[18px]" :class="{ 'motion-safe:animate-spin': pending }" aria-hidden="true">{{ pending ? 'progress_activity' : 'bolt' }}</span>
            <span data-design-text-token="label-lg">{{ pending ? '处理中…' : '生成 V1.0 测试用例' }}</span>
          </button>
        </footer>
        <section v-if="generatedCases.length" class="rounded-md border border-light-outline-variant bg-light-surface-container-low p-gutter-md" aria-labelledby="generated-cases-title">
          <div class="flex flex-wrap items-center justify-between gap-gutter-xs">
            <h3 id="generated-cases-title" class="font-title text-title-sm">实时预览 · {{ generatedCases.length }} 条</h3>
            <span class="text-body-sm text-light-on-surface-variant">{{ pending ? '整批生成后保存 V1.0' : '本轮预览未保存' }}</span>
          </div>
          <ul class="mt-gutter-sm max-h-72 divide-y divide-light-outline-variant overflow-y-auto">
            <li v-for="test in generatedCases" :key="test.id">
              <details>
                <summary class="cursor-pointer py-2 text-body-sm text-light-on-surface">
                  <span class="whitespace-nowrap font-mono text-mono-sm text-light-on-surface-variant">{{ test.id }}</span>
                  <span class="ml-2 inline-flex whitespace-nowrap rounded-full bg-light-secondary-container px-2 py-0.5 text-label-md text-light-on-secondary-container">{{ test.type }}</span>
                  <span class="ml-2 whitespace-nowrap font-mono text-mono-sm text-light-primary">{{ test.point }}</span>
                  <span class="ml-2 break-words">{{ test.title }}</span>
                </summary>
                <dl class="space-y-1 px-3 pb-3 text-body-sm">
                  <dt class="font-medium">操作步骤</dt><dd class="whitespace-pre-wrap">{{ test.steps }}</dd>
                  <dt class="font-medium">预期结果</dt><dd class="whitespace-pre-wrap">{{ test.expected }}</dd>
                </dl>
              </details>
            </li>
          </ul>
        </section>
      </section>
    </main>
  </div>
<PrototypeDialog :dialog="dialog" :form="form" @close="closeDialog" @submit="submitDialog" />
</div>
</template>

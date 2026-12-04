<script setup>
import { usePrototype } from '../prototype.js'
import PrototypeDialog from '../components/PrototypeDialog.vue'
import ProjectHeader from '../components/ProjectHeader.vue'
import LiveDashboard from '../components/LiveDashboard.vue'
const { act, go, message, dialog, closeDialog, submitDialog, form, demo, preview } = usePrototype('Dashboard')
</script>

<template>
<div class="min-h-screen md:min-h-[1024px] bg-light-surface text-light-on-surface font-body">
<div class="screen-container max-w-7xl mx-auto px-page-margin py-gutter-lg flex flex-col gap-gutter-lg">
    <!-- Shared Project App Shell Header (Mirrors image.png) -->
    <ProjectHeader />

    <!-- Overview Title Row (Mirrors image.png) -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="flex items-center gap-gutter-sm">
        <h1 class="font-headline text-headline-lg text-light-on-surface" data-design-text-token="headline-lg">项目看板</h1>
        <button @click="act($event)" type="button" aria-label="复制看板链接" class="w-7 h-7 rounded-full bg-light-surface-container-lowest border border-light-outline-variant flex items-center justify-center text-light-on-surface-variant hover:text-light-on-surface">
          <span class="material-symbols-outlined text-[15px]" aria-hidden="true">link</span>
        </button>
      </div>

      <div class="flex flex-wrap items-center gap-gutter-sm">
        <div class="inline-flex items-center gap-gutter-sm px-3.5 py-1.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant text-body-sm">
          <span class="material-symbols-outlined text-[16px] text-light-on-surface-variant" aria-hidden="true">folder_open</span>
          <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">{{ demo.project.title }}</span>
          <span class="material-symbols-outlined text-[16px] text-light-on-surface-variant" aria-hidden="true">expand_more</span>
        </div>
        <span v-if="preview" class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">对比版本</span>
        <div v-if="preview" class="inline-flex items-center gap-gutter-sm px-3.5 py-1.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant text-body-sm">
          <span class="material-symbols-outlined text-[16px] text-light-on-surface-variant" aria-hidden="true">history</span>
          <span class="font-mono text-mono-sm text-light-on-surface tabular-nums" data-design-text-token="mono-sm">V1.0 → V2.0</span>
          <span class="material-symbols-outlined text-[16px] text-light-on-surface-variant" aria-hidden="true">expand_more</span>
        </div>
        <button @click="go('generate')" data-component-id="button-with-icon" data-component-type="button" data-component-variant="with-icon" type="button" class="inline-flex items-center gap-gutter-xs px-4 py-1.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-label text-label-md hover:bg-light-surface-container-low">
          <span data-design-text-token="label-md">新建用例集</span>
          <span class="material-symbols-outlined text-[16px]" aria-hidden="true">add</span>
        </button>
      </div>
    </div>

    <!-- Bento Grid Row 1 (8 cols left + 4 cols right, matching image.png) -->
    <main v-if="preview && demo.projectId === 'payment'" class="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg items-stretch">
      <!-- Left Card: 五维质量评估柱状图 + Qwen AI Prompt Bar -->
      <section data-component-id="card-elevated" data-component-type="card" data-component-variant="elevated" class="lg:col-span-8 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col justify-between gap-gutter-md">
        <header class="flex items-center justify-between">
          <div>
            <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">五维质量评估</h2>
            <p class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">{{ demo.project.title }} · V2.0 正式版本 · 评估于 2026-12-02 14:30</p>
          </div>
          <button @click="act($event)" type="button" aria-label="更多" class="w-8 h-8 rounded-full border border-light-outline-variant flex items-center justify-center text-light-on-surface-variant hover:bg-light-surface-container-low">
            <span class="material-symbols-outlined text-[18px]" aria-hidden="true">more_horiz</span>
          </button>
        </header>

        <!-- 5-Bar Chart with Diagonal Stripes & Floating Tooltip -->
        <div class="relative pt-gutter-md pb-gutter-sm">
          <div class="grid grid-cols-5 gap-gutter-md items-end h-56">
            <!-- Bar 1: 需求覆盖率 30% -->
            <div class="flex flex-col items-center gap-gutter-xs h-full justify-end">
              <div class="text-center mb-1">
                <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">需求覆盖率 (30%)</div>
                <div class="font-headline text-title-lg tabular-nums text-light-on-surface" data-design-text-token="title-lg">91.7</div>
              </div>
              <div class="w-full h-36 rounded-t-md stripe-blue-soft relative"></div>
            </div>
            <!-- Bar 2: 完整性 25% -->
            <div class="flex flex-col items-center gap-gutter-xs h-full justify-end">
              <div class="text-center mb-1">
                <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">完整性 (25%)</div>
                <div class="font-headline text-title-lg tabular-nums text-light-on-surface" data-design-text-token="title-lg">88.0</div>
              </div>
              <div class="w-full h-32 rounded-t-md stripe-blue-soft relative"></div>
            </div>
            <!-- Bar 3: 可追溯性 20% (Highlighted with Tooltip) -->
            <div class="flex flex-col items-center gap-gutter-xs h-full justify-end relative">
              <div class="text-center mb-1">
                <div class="font-body text-body-sm text-light-on-surface font-medium" data-design-text-token="body-sm">可追溯性 (20%)</div>
                <div class="font-headline text-title-lg tabular-nums text-light-primary" data-design-text-token="title-lg">85.0</div>
              </div>
              <!-- Floating Tooltip Pill -->
              <div class="hidden md:block absolute top-12 z-10 whitespace-nowrap px-3 py-1.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant shadow-md font-body text-body-sm text-light-on-surface tabular-nums">
                85.0 分 | 权重 20% | 待核对: 2 条用例
              </div>
              <div class="w-full h-28 rounded-t-md bg-light-primary-container relative shadow-sm"></div>
            </div>
            <!-- Bar 4: 规范性 15% -->
            <div class="flex flex-col items-center gap-gutter-xs h-full justify-end">
              <div class="text-center mb-1">
                <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">规范性 (15%)</div>
                <div class="font-headline text-title-lg tabular-nums text-light-on-surface" data-design-text-token="title-lg">86.5</div>
              </div>
              <div class="w-full h-28 rounded-t-md stripe-blue-soft relative"></div>
            </div>
            <!-- Bar 5: 冗余度 10% -->
            <div class="flex flex-col items-center gap-gutter-xs h-full justify-end">
              <div class="text-center mb-1">
                <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">冗余度 (10%)</div>
                <div class="font-headline text-title-lg tabular-nums text-light-on-surface" data-design-text-token="title-lg">92.0</div>
              </div>
              <div class="w-full h-36 rounded-t-md stripe-blue-soft relative"></div>
            </div>
          </div>
        </div>

        <!-- Integrated Qwen AI Prompt Bar (Mirrors image.png bottom strip) -->
        <div class="rounded-md bg-light-surface-container-low border border-light-outline-variant p-gutter-md flex flex-col gap-gutter-sm">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-gutter-xs font-label text-label-md text-light-primary" data-design-text-token="label-md">
              <span class="material-symbols-outlined text-[16px]" aria-hidden="true">auto_awesome</span>
              <span>查看与定位扣分项</span>
            </div>
            <span class="material-symbols-outlined text-[16px] text-light-on-surface-variant" aria-hidden="true">keyboard_arrow_up</span>
          </div>
          <div class="flex items-center gap-gutter-sm px-3.5 py-2 rounded-md bg-light-surface-container-lowest border border-light-outline-variant">
            <span class="font-body text-body-md text-light-on-surface" data-design-text-token="body-md">查看可追溯性问题与对应的优化建议</span>
            <span class="px-2 py-0.5 rounded-sm bg-warning-container text-on-warning-container font-mono text-mono-sm" data-design-text-token="mono-sm">/订单支付中心 V2</span>
          </div>
        </div>
      </section>

      <!-- Right Top Card: 加权总分与覆盖概况 (Mirrors Gross Volume in image.png) -->
      <section data-component-id="card-elevated" data-component-type="card" data-component-variant="elevated" class="lg:col-span-4 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col justify-between gap-gutter-md">
        <header class="flex items-center justify-between">
          <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">加权质量总分</h2>
          <button @click="act($event)" type="button" aria-label="更多" class="w-8 h-8 rounded-full border border-light-outline-variant flex items-center justify-center text-light-on-surface-variant hover:bg-light-surface-container-low">
            <span class="material-symbols-outlined text-[18px]" aria-hidden="true">more_horiz</span>
          </button>
        </header>

        <div class="flex items-baseline gap-gutter-sm">
          <span class="font-headline text-display-lg tabular-nums text-light-on-surface" data-design-text-token="display-lg">88.7</span>
          <span class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-success-container text-on-success-container font-label text-label-md tabular-nums" data-design-text-token="label-md">▲ 6.1 分</span>
        </div>

        <div class="flex flex-col gap-gutter-md">
          <div class="flex flex-col gap-gutter-xs">
            <div class="flex items-center justify-between font-body text-body-md">
              <span class="text-light-on-surface-variant" data-design-text-token="body-md">已覆盖需求点</span>
              <span class="font-mono text-mono-sm text-light-on-surface tabular-nums" data-design-text-token="mono-sm">22 / 24 项</span>
            </div>
            <div class="w-full h-3 rounded-full bg-light-surface-container overflow-hidden">
              <div class="h-full rounded-full stripe-green" style="width: 91.7%"></div>
            </div>
          </div>

          <div class="flex flex-col gap-gutter-xs">
            <div class="flex items-center justify-between font-body text-body-md">
              <span class="text-light-on-surface-variant" data-design-text-token="body-md">有效关联用例</span>
              <span class="font-mono text-mono-sm text-light-on-surface tabular-nums" data-design-text-token="mono-sm">46 / 48 条</span>
            </div>
            <div class="w-full h-3 rounded-full bg-light-surface-container overflow-hidden">
              <div class="h-full rounded-full stripe-blue" style="width: 85%"></div>
            </div>
          </div>

          <div class="flex flex-col gap-gutter-xs">
            <div class="flex items-center justify-between font-body text-body-md">
              <span class="text-light-on-surface-variant" data-design-text-token="body-md">未覆盖需求点</span>
              <span class="font-mono text-mono-sm text-light-on-surface tabular-nums" data-design-text-token="mono-sm">2 项</span>
            </div>
            <div class="w-full h-3 rounded-full bg-light-surface-container overflow-hidden">
              <div class="h-full rounded-full stripe-rose" style="width: 18%"></div>
            </div>
          </div>
        </div>
      </section>

      <!-- Bottom Row Left: 版本评分趋势 (Mirrors Retention step chart in image.png) -->
      <section class="lg:col-span-4 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col justify-between gap-gutter-md">
        <header class="flex items-center justify-between">
          <div>
            <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">版本评分趋势</h2>
            <RouterLink :to="{ name: 'versions' }" class="font-body text-body-sm text-light-on-surface-variant hover:text-light-primary" data-design-text-token="body-sm">查看正式版本和评分变化</RouterLink>
          </div>
          <span class="px-2.5 py-0.5 rounded-full bg-rose-container text-on-rose-container font-mono text-mono-sm tabular-nums" data-design-text-token="mono-sm">88.7 分</span>
        </header>

        <div class="h-36 flex items-end justify-between gap-gutter-sm pt-gutter-md border-b border-light-outline-variant pb-2">
          <div class="flex-1 flex flex-col items-center gap-1">
            <span class="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">82.6</span>
            <div class="w-full bg-rose-container rounded-t-sm h-14 border-t-2 border-rose-accent"></div>
          </div>
          <div class="flex-1 flex flex-col items-center gap-1">
            <span class="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">84.0</span>
            <div class="w-full bg-rose-container rounded-t-sm h-20 border-t-2 border-rose-accent"></div>
          </div>
          <div class="flex-1 flex flex-col items-center gap-1">
            <span class="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">85.1</span>
            <div class="w-full bg-rose-container rounded-t-sm h-24 border-t-2 border-rose-accent"></div>
          </div>
          <div class="flex-1 flex flex-col items-center gap-1">
            <span class="font-mono text-mono-sm text-rose-accent font-semibold tabular-nums">88.7</span>
            <div class="w-full bg-rose-container rounded-t-sm h-28 border-t-2 border-rose-accent"></div>
          </div>
        </div>
        <div class="flex items-center justify-between font-mono text-mono-sm text-light-on-surface-variant">
          <span>V1.0</span>
          <span>V1.1</span>
          <span>V1.2</span>
          <span class="text-light-on-surface font-semibold">V2.0</span>
        </div>
      </section>

      <!-- Bottom Row Middle: 用例统计与类型分布 (Mirrors Transactions & Customers stacked cards) -->
      <div class="lg:col-span-4 flex flex-col gap-gutter-lg">
        <section class="flex-1 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col justify-between gap-gutter-sm">
          <header class="flex items-center justify-between">
            <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">最新正式用例数</h2>
            <span class="px-2.5 py-0.5 rounded-full bg-light-surface-container font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">占比最高: 功能</span>
          </header>
          <div class="flex items-end justify-between gap-gutter-md">
            <div>
              <span class="font-headline text-headline-lg tabular-nums text-light-on-surface" data-design-text-token="headline-lg">48</span>
              <span class="font-body text-body-sm text-light-on-surface-variant ml-1">条</span>
            </div>
            <div class="flex items-end gap-1.5">
              <div class="flex flex-col gap-1"><span class="w-2.5 h-2.5 rounded-full bg-success"></span><span class="w-2.5 h-2.5 rounded-full bg-success"></span><span class="w-2.5 h-2.5 rounded-full bg-success"></span><span class="w-2.5 h-2.5 rounded-full bg-success"></span></div>
              <div class="flex flex-col gap-1"><span class="w-2.5 h-2.5 rounded-full bg-success-container"></span><span class="w-2.5 h-2.5 rounded-full bg-success"></span><span class="w-2.5 h-2.5 rounded-full bg-success"></span></div>
              <div class="flex flex-col gap-1"><span class="w-2.5 h-2.5 rounded-full bg-success"></span><span class="w-2.5 h-2.5 rounded-full bg-success"></span></div>
              <div class="flex flex-col gap-1"><span class="w-2.5 h-2.5 rounded-full bg-success-container"></span></div>
            </div>
            <div class="text-right">
              <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">较 V1.0</div>
              <div class="font-mono text-mono-sm text-success tabular-nums">+8 条</div>
            </div>
          </div>
        </section>

        <section class="flex-1 bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-xl shadow-sm flex flex-col justify-between gap-gutter-sm">
          <header class="flex items-center justify-between">
            <h2 class="font-title text-title-md text-light-on-surface" data-design-text-token="title-md">项目需求点总数</h2>
            <span class="px-2.5 py-0.5 rounded-full bg-light-surface-container font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">覆盖率 91.7%</span>
          </header>
          <div class="flex items-end justify-between gap-gutter-md">
            <div>
              <span class="font-headline text-headline-lg tabular-nums text-light-on-surface" data-design-text-token="headline-lg">24</span>
              <span class="font-body text-body-sm text-light-on-surface-variant ml-1">项</span>
            </div>
            <div class="flex items-end gap-1.5">
              <div class="flex flex-col gap-1"><span class="w-2.5 h-2.5 rounded-full bg-light-primary-container"></span><span class="w-2.5 h-2.5 rounded-full bg-light-primary-container"></span></div>
              <div class="flex flex-col gap-1"><span class="w-2.5 h-2.5 rounded-full bg-light-primary-container"></span><span class="w-2.5 h-2.5 rounded-full bg-light-primary-container"></span><span class="w-2.5 h-2.5 rounded-full bg-light-primary-container"></span></div>
              <div class="flex flex-col gap-1"><span class="w-2.5 h-2.5 rounded-full bg-light-secondary-container"></span><span class="w-2.5 h-2.5 rounded-full bg-light-primary-container"></span></div>
            </div>
            <div class="text-right">
              <div class="font-body text-body-sm text-light-on-surface-variant" data-design-text-token="body-sm">待补充</div>
              <div class="font-mono text-mono-sm text-light-primary tabular-nums">2 项边界</div>
            </div>
          </div>
        </section>
      </div>

      <!-- Bottom Row Right: Gradient AI Insight Card (Mirrors Insights card in image.png) -->
      <section class="lg:col-span-4 rounded-lg insight-gradient p-gutter-xl text-light-on-primary shadow-sm flex flex-col justify-between gap-gutter-lg">
        <div class="flex items-center justify-between">
          <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-light-on-primary/15 border border-light-on-primary/20 font-label text-label-md text-light-on-primary" data-design-text-token="label-md">
            <span class="material-symbols-outlined text-[15px]" aria-hidden="true">lightbulb</span>
            <span>Qwen 质量洞察</span>
          </span>
        </div>

        <div class="flex flex-col gap-gutter-sm">
          <div class="font-headline text-display-lg tabular-nums text-light-on-primary" data-design-text-token="display-lg">91.7%</div>
          <p class="font-title text-title-md text-light-on-primary" data-design-text-token="title-md">需求覆盖率较 V1.0 提升 14.2%，已补充 6 条边界与异常用例。</p>
          <p class="font-body text-body-sm text-light-on-primary/80" data-design-text-token="body-sm">建议优先核对 REQ-19「并发退款幂等校验」与 REQ-22「超时关单补偿」两条未覆盖需求。</p>
        </div>

        <div class="grid grid-cols-3 gap-gutter-xs pt-gutter-sm">
          <div class="h-1 rounded-full bg-light-on-primary"></div>
          <div class="h-1 rounded-full bg-light-on-primary/35"></div>
          <div class="h-1 rounded-full bg-light-on-primary/35"></div>
        </div>
      </section>
    </main>
    <LiveDashboard v-else />
  </div>
<p v-if="message" role="status" class="status-note mx-auto mt-gutter-md max-w-7xl">{{ message }}</p>
<PrototypeDialog :dialog="dialog" :form="form" @close="closeDialog" @submit="submitDialog" />
</div>
</template>

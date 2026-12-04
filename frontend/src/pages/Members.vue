<script setup>
import { usePrototype } from '../prototype.js'
import PrototypeDialog from '../components/PrototypeDialog.vue'
import ProjectHeader from '../components/ProjectHeader.vue'
const { act, message, dialog, closeDialog, submitDialog, form, demo, filter, memberAccount, memberRole, changeMember } = usePrototype('Members')
</script>

<template>
<div class="min-h-screen md:min-h-[1024px] bg-light-surface text-light-on-surface font-body">
<div class="screen-container max-w-7xl mx-auto px-page-margin py-gutter-lg flex flex-col gap-gutter-lg">
    <!-- Shared Project App Shell Header -->
    <ProjectHeader />
    <p v-if="demo.project.role !== '项目管理者'" class="status-note">项目成员由项目管理者维护。</p>
    <template v-else>

    <!-- Page Title & Actions -->
    <div class="flex flex-wrap items-center justify-between gap-gutter-md">
      <div class="flex flex-col gap-gutter-xs">
        <div class="flex items-center gap-gutter-sm">
          <h1 class="font-headline text-headline-lg text-light-on-surface" data-design-text-token="headline-lg">项目成员</h1>
          <span class="px-3 py-1 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-label text-label-md text-light-on-surface-variant tabular-nums" data-design-text-token="label-md">{{ demo.project.title }} · {{ demo.members.length }} 名成员</span>
        </div>
        <p class="font-body text-body-md text-light-on-surface-variant" data-design-text-token="body-md">仅项目管理者可见与管理成员角色；项目始终至少保留一位项目管理者。</p>
      </div>

      <button @click="act($event)" data-component-id="button-primary" data-component-type="button" data-component-variant="primary" type="button" class="inline-flex items-center gap-gutter-xs px-5 py-2 rounded-full bg-light-inverse-surface text-light-inverse-on-surface font-label text-label-lg hover:opacity-90 transition-colors duration-state-change">
        <span class="material-symbols-outlined text-[18px]" aria-hidden="true">person_add</span>
        <span data-design-text-token="label-lg">添加成员</span>
      </button>
    </div>

    <!-- Quick Add Member Bar -->
    <section class="bg-light-surface-container-lowest rounded-lg border border-light-outline-variant p-gutter-lg shadow-sm flex flex-wrap items-end gap-gutter-md">
      <label class="flex-1 min-w-[240px] flex flex-col gap-gutter-xs">
        <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">通过已注册账号添加</span>
        <input v-model="memberAccount" type="text" placeholder="输入成员账号标识（如 chen.yu@company.cn）" class="w-full px-3.5 py-2 rounded-md bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md placeholder:text-light-outline focus:border-light-primary focus:ring-1 focus:ring-light-primary">
      </label>
      <label class="w-48 flex flex-col gap-gutter-xs">
        <span class="font-label text-label-md text-light-on-surface" data-design-text-token="label-md">分配项目角色</span>
        <select v-model="memberRole" class="w-full px-3.5 py-2 rounded-md bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-body text-body-md focus:border-light-primary focus:ring-1 focus:ring-light-primary">
          <option>测试人员</option>
          <option>项目管理者</option>
        </select>
      </label>
      <button @click="act($event)" data-component-id="button-secondary" data-component-type="button" data-component-variant="secondary" type="button" class="px-5 py-2 rounded-full bg-light-surface-container-lowest text-light-on-surface border border-light-outline-variant font-label text-label-lg hover:bg-light-surface-container-low">
        <span data-design-text-token="label-lg">确认添加</span>
      </button>
    </section>

    <!-- Members Table -->
    <main data-component-id="table-standard" data-component-type="table" data-component-variant="standard" class="bg-light-surface-container-lowest rounded-lg border border-light-outline-variant overflow-hidden shadow-sm">
      <div class="overflow-x-auto">
        <table class="responsive-table w-full text-left border-collapse">
          <thead>
            <tr class="bg-light-surface-container-low border-b border-light-outline-variant">
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">成员信息</th>
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">账号标识</th>
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">项目角色</th>
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant" data-design-text-token="label-md">加入时间</th>
              <th scope="col" class="px-gutter-lg py-3 font-label text-label-md text-light-on-surface-variant text-right" data-design-text-token="label-md">操作</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-light-outline-variant">
<tr v-for="member in demo.members" :key="member.account" class="hover:bg-light-surface-container-low">
              <td class="px-gutter-lg py-3.5">
                <div class="flex items-center gap-gutter-sm">
                  <div class="w-8 h-8 rounded-full bg-light-secondary-container text-light-on-secondary-container flex items-center justify-center font-label text-label-md">{{ member.name[0] }}</div>
                  <div class="font-body text-body-md font-medium text-light-on-surface" data-design-text-token="body-md">{{ member.name }}</div>
                </div>
              </td>
              <td class="px-gutter-lg py-3.5 font-mono text-mono-sm text-light-on-surface-variant" data-design-text-token="mono-sm">{{ member.account }}</td>
              <td class="px-gutter-lg py-3.5">
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-label text-label-md" data-design-text-token="label-md">{{ member.role }}</span>
              </td>
              <td class="px-gutter-lg py-3.5 font-mono text-mono-sm text-light-on-surface-variant tabular-nums" data-design-text-token="mono-sm">{{ member.joined }}</td>
              <td class="px-gutter-lg py-3.5 text-right">
                <span v-if="member.role === '项目管理者' && demo.members.filter(item => item.role === '项目管理者').length === 1" class="text-light-on-surface-variant">唯一管理者</span><div v-else class="inline-flex items-center gap-gutter-sm">
                  <button @click="changeMember(member, false)" type="button" class="font-label text-label-md text-light-primary hover:underline" data-design-text-token="label-md">调整角色</button>
                  <button @click="changeMember(member, true)" type="button" class="font-label text-label-md text-light-error hover:underline" data-design-text-token="label-md">移除</button>
                </div>
              </td>
            </tr>
</tbody>
        </table>
      </div>
    </main>
    </template>
  </div>
<p v-if="message" role="status" class="status-note mx-auto mt-gutter-md max-w-7xl">{{ message }}</p>
<PrototypeDialog :dialog="dialog" :form="form" @close="closeDialog" @submit="submitDialog" />
</div>
</template>

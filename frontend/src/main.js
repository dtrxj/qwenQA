import { createApp } from 'vue'
import { createRouter, createWebHashHistory } from 'vue-router'
import '@fontsource/chivo/latin-600.css'
import '@fontsource/chivo/latin-700.css'
import '@fontsource/plus-jakarta-sans/latin-400.css'
import '@fontsource/plus-jakarta-sans/latin-500.css'
import '@fontsource/plus-jakarta-sans/latin-600.css'
import '@fontsource/geist-mono/latin-500.css'
import './material-symbols.css'
import './style.css'
import App from './App.vue'
import { api, live, loadHealth, loadProject, loadProjects, loadSuite, preview, setUser } from './api.js'
import { demo } from './demo.js'

const pages = import.meta.glob('./pages/*.vue')
const routes = [
  ['/', 'login', '登录与注册', 'Auth'],
  ['/projects', 'projects', '项目列表', 'Projects'],
  ['/dashboard', 'dashboard', '项目看板', 'Dashboard'],
  ['/members', 'members', '项目成员', 'Members'],
  ['/suites', 'suites', '用例集列表', 'Suites'],
  ['/generate', 'generate', '需求录入与生成', 'Generate'],
  ['/cases', 'cases', '用例集详情', 'Cases'],
  ['/project-cases', 'project-cases', '项目正式用例详情', 'ProjectCases'],
  ['/report', 'report', '质量评估报告', 'Report'],
  ['/optimize', 'optimize', '优化建议与采纳', 'Optimize'],
  ['/versions', 'versions', '版本历史与对比', 'Versions'],
].map(([path, name, title, page]) => ({ path, name, meta: { title }, component: pages[`./pages/${page}.vue`] }))

routes.push({ path: '/:pathMatch(.*)*', redirect: '/' })
const router = createRouter({ history: createWebHashHistory(), routes, scrollBehavior: to =>
  to.name === 'report' && ['all', 'missing'].includes(to.query.coverage)
    ? { el: '#requirement-coverage', top: 24 }
    : { top: 0 },
})
router.beforeEach(async to => {
  if (preview || to.name === 'login') return
  try {
    if (!live.user) {
      setUser(await api('/auth/me'))
      await loadHealth()
    }
    if (!demo.projects.length || to.name === 'projects' || !demo.projects.some(project => project.id === demo.projectId && project.roleKey)) {
      await loadProjects()
    }
    if (to.name === 'projects') return
    if (!demo.projectId) return { name: 'projects' }
    await loadProject(typeof to.query.project === 'string' ? to.query.project : demo.projectId)
    if (['cases', 'report', 'optimize', 'versions'].includes(to.name)) {
      const suiteId = typeof to.query.suite === 'string' ? to.query.suite : demo.suiteId
      if (!demo.suites.some(suite => suite.id === suiteId)) return { name: 'suites' }
      await loadSuite(suiteId)
    } else if (to.name === 'dashboard' && demo.suiteId) {
      await loadSuite()
    }
  } catch (error) {
    live.error = error.message
    if (error.status === 401 || !live.user || to.name === 'projects') {
      live.user = null
      return { name: 'login', query: { next: to.fullPath } }
    }
    return { name: 'projects' }
  }
})
router.afterEach(route => { document.title = `${route.meta.title} — QwenQA` })
createApp(App).use(router).mount('#app')

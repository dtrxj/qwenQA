import { reactive } from 'vue'
import { demo } from './demo.js'

export const preview = new URLSearchParams(location.search).get('demo') === '1'
export const live = reactive({ user: null, mode: null, ruleset: null, registration: null, registrationMinPasswordLength: 8, distribution: {}, error: '' })

export async function loadHealth() {
  const result = await api('/health')
  live.mode = result.mode
  live.ruleset = result.ruleset
  live.registration = result.registration
  live.registrationMinPasswordLength = result.registrationMinPasswordLength || 8
}

export async function api(path, { method = 'GET', data, raw = false, signal, accept } = {}) {
  const multipart = data instanceof FormData
  let response
  try {
    response = await fetch('/api' + path, {
      method,
      signal,
      credentials: 'same-origin',
      headers: {
        ...(data && !multipart ? { 'Content-Type': 'application/json' } : {}),
        ...(accept ? { Accept: accept } : {}),
      },
      body: data ? multipart ? data : JSON.stringify(data) : undefined,
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('暂时无法连接 QwenQA，请检查网络后重试。')
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}))
    let detail = payload.detail
    if (Array.isArray(detail)) {
      const errors = detail.map(item => {
        const field = { account: '账号（邮箱或工号）', password: '密码（8–128 字符）', name: '显示名称', title: '名称', points: '需求点', types: '测试类型' }[item.loc.at(-1)]
        return field ? '请检查' + field + '。' : item.msg
      })
      detail = errors.join(' ')
    }
    const error = new Error(detail || '请求失败，请稍后重试。')
    error.status = response.status
    if (response.status === 401 && !path.startsWith('/auth/')) {
      live.user = null
      live.error = error.message
      location.hash = '/?next=' + encodeURIComponent(location.hash.slice(1))
    }
    throw error
  }
  if (raw) return response
  return response.status === 204 ? null : response.json()
}

export async function generateSuiteStream(projectId, data, onCase, signal) {
  const response = await api('/projects/' + projectId + '/suites/stream', { method: 'POST', data, raw: true, signal })
  return readSuiteStream(response, event => { if (event.type === 'case') onCase(event.case) }, '生成')
}

export async function evaluateSuiteStream(path, data, onProgress) {
  const response = await api(path, { method: 'POST', data, raw: true, accept: 'application/x-ndjson' })
  return readSuiteStream(response, event => { if (event.type === 'progress') onProgress(event) }, '评估')
}

async function readSuiteStream(response, onEvent, operation) {
  if (!response.body) throw new Error('无法读取' + operation + '结果，请重试。')
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let suite
  function receive(line) {
    if (!line.trim()) return
    const event = JSON.parse(line)
    if (event.type === 'complete') suite = event.suite
    if (event.type === 'error') throw new Error(event.detail)
    onEvent(event)
  }
  try {
    for (;;) {
      const { done, value } = await reader.read()
      buffer += decoder.decode(value, { stream: !done })
      const lines = buffer.split('\n')
      buffer = lines.pop()
      for (const line of lines) receive(line)
      if (done) {
        receive(buffer)
        break
      }
    }
  } catch (error) {
    if (error instanceof SyntaxError || error instanceof TypeError) {
      throw new Error(operation + '连接中断，请重新打开用例集确认结果。', { cause: error })
    }
    throw error
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
  if (!suite) throw new Error(operation + '连接在返回结果前中断，请重新打开用例集确认结果。')
  return suite
}

export function setUser(user) {
  live.user = user
  demo.account = user.name
}

export async function loadProjects() {
  demo.projects = await api('/projects')
  const preferred = demo.projects.find(project => project.id === sessionStorage.getItem('qwenqa.project'))
  if (!demo.projects.some(project => project.id === demo.projectId)) {
    demo.projectId = (preferred || demo.projects[0])?.id || ''
  }
}

export async function loadProject(id = demo.projectId) {
  if (!id || !demo.projects.some(project => project.id === id)) throw new Error('请先选择或创建项目。')
  const detail = await api('/projects/' + id)
  demo.projectId = id
  sessionStorage.setItem('qwenqa.project', id)
  const index = demo.projects.findIndex(project => project.id === id)
  demo.projects.splice(index, 1, detail.project)
  demo.suitesByProject[id] = detail.suites
  demo.membersByProject[id] = detail.members
  live.distribution = detail.distribution
  const preferred = detail.suites.find(suite => suite.id === sessionStorage.getItem('qwenqa.suite.' + id))
  if (!detail.suites.some(suite => suite.id === demo.suiteId)) demo.suiteId = (preferred || detail.suites[0])?.id || ''
  return detail
}

export function syncSuite(detail) {
  const id = detail.id
  demo.projectId = detail.projectId
  demo.suiteId = id
  sessionStorage.setItem('qwenqa.suite.' + detail.projectId, id)
  const { cases, points, versions, report, rawText, types, ...summary } = detail
  const suites = demo.suitesByProject[detail.projectId] ||= []
  const index = suites.findIndex(suite => suite.id === id)
  if (index < 0) suites.unshift(summary)
  else suites.splice(index, 1, summary)
  demo.casesBySuite[id] = cases
  demo.pointsBySuite[id] = points
  demo.versionsBySuite[id] = versions
  demo.reportsBySuite[id] = report
  demo.dirtySuites[id] = !report
  return detail
}

export const loadSuite = async (id = demo.suiteId) => syncSuite(await api('/suites/' + id))

export async function download(path, fallback) {
  const response = await api(path, { raw: true })
  const encoded = response.headers.get('Content-Disposition')?.match(/filename\*=UTF-8''([^;]+)/i)?.[1]
  const object = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = object
  link.download = encoded ? decodeURIComponent(encoded) : fallback
  link.click()
  setTimeout(() => URL.revokeObjectURL(object), 1000)
}

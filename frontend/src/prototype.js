import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  createProject, createSuite, demo, demoPoints, dimensions, formatCaseId, now,
  openProject, previewEvaluation, SUITE_NAME_LIMIT, total, types, waitForPreview,
} from './demo.js'
import { api, download, evaluateSuiteStream, generateSuiteStream, live, loadHealth, loadProject, preview, setUser, syncSuite } from './api.js'

const recommendations = [
  { id: 'modify', label: '修改', caseId: 'TC-022', decision: 'accept' },
  { id: 'add', label: '新增', caseId: 'TC-049', decision: 'accept' },
  { id: 'remove', label: '删除', caseId: 'TC-031', decision: 'reject' },
]
const emptyCase = () => ({ id: '', title: '', type: '功能', point: '', setup: '', data: '', steps: '', expected: '' })
const field = (key, label, options = {}) => ({ key, label, ...options })
const sampleSource = '收银台需求规格说明书_v2.4.docx'
const suiteListFilters = new Map()
export function usePrototype(screen) {
  const router = useRouter()
  const route = useRoute()
  const go = (name, query) => router.push({ name, query: name === 'generate' ? { fresh: '1' } : query })
  const fresh = screen === 'Generate' && (!preview || route.query.fresh === '1')
  const authTab = ref('login')
  const showPassword = ref(false)
  const accountName = ref('')
  const sourceName = ref(fresh ? '' : sampleSource)
  const sourceText = ref('')
  const suiteName = ref(fresh ? '' : '收银台组合支付与优惠券核销')
  const points = ref(fresh ? [] : demoPoints.map(point => ({ ...point })))
  const testTypes = ref(['功能', '边界', '异常'])
  const suiteListKey = screen === 'Suites' && (live.user?.id || 'preview') + ':' + demo.projectId
  const suiteListFilter = suiteListFilters.get(suiteListKey)
  const search = ref(suiteListFilter?.search || '')
  const typeFilter = ref('')
  const pointFilter = ref('')
  const filter = ref(suiteListFilter?.filter || '')
  if (suiteListKey) watch([search, filter], ([search, filter]) => suiteListFilters.set(suiteListKey, { search, filter }))
  const message = ref(live.error)
  live.error = ''
  const pending = ref(false)
  const generatedCases = ref([])
  let generationController
  if (screen === 'Generate') onUnmounted(() => generationController?.abort())
  const dialog = ref(null)
  const form = reactive({})
  const editing = ref({ ...(demo.cases[2] || demo.cases[0] || emptyCase()) })
  const editorOpen = ref(false)
  const memberAccount = ref('')
  const memberRole = ref('测试人员')
  const plan = ref(null)
  const suggestions = ref(preview ? recommendations.map(item => ({ ...item })) : [])
  const fromVersion = ref(demo.versions[0]?.id || '')
  const toVersion = ref(demo.versions.at(-1)?.id || '')
  const activeVersion = computed(() => demo.versions.find(item => item.id === route.query.version))
  const report = computed(() => activeVersion.value ? activeVersion.value.report : demo.reportsBySuite[demo.suiteId])
  const isDefaultReport = computed(() => preview && demo.suiteId === 'checkout' && !report.value)
  const accepted = computed(() => suggestions.value.filter(item => item.decision === 'accept'))
  const rejected = computed(() => suggestions.value.filter(item => item.decision === 'reject'))
  const projects = computed(() => demo.projects.filter(project => {
    const matchesRole = route.query.scope === 'owned' ? project.role === '项目管理者'
      : route.query.scope === 'joined' ? project.role === '测试人员' : true
    return matchesRole && (project.title + project.description).includes(search.value.trim())
  }))
  const suites = computed(() => demo.suites.filter(suite => suite.title.includes(search.value.trim())
    && (!filter.value || (filter.value === 'scored') === (suite.score != null && suite.score !== ''))))
  const cases = computed(() => demo.cases.filter(test => (test.id + test.title).includes(search.value.trim())
    && (!typeFilter.value || test.type === typeFilter.value) && (!pointFilter.value || test.point === pointFilter.value)))
  const comparedFrom = computed(() => demo.versions.find(version => version.id === fromVersion.value))
  const comparedTo = computed(() => demo.versions.find(version => version.id === toVersion.value))
  const filteredSuggestions = computed(() => suggestions.value.filter(item => !filter.value || item.label === filter.value))
  const differences = computed(() => {
    if (!comparedFrom.value?.cases || !comparedTo.value?.cases) return []
    const before = new Map(comparedFrom.value.cases.map(test => [test.id, test]))
    const after = new Map(comparedTo.value.cases.map(test => [test.id, test]))
    return [...new Set([...before.keys(), ...after.keys()])].flatMap(id => {
      const previous = before.get(id)
      const next = after.get(id)
      if (JSON.stringify(previous) === JSON.stringify(next)) return []
      return [{ id, before: previous, after: next, label: !previous ? '新增' : !next ? '删除' : '修改' }]
    })
  })

  if (screen === 'Cases' && route.query.item) {
    const test = demo.cases.find(item => item.id === route.query.item || item.point === route.query.item)
    if (test) chooseCase(test)
    else message.value = '该编号属于完整示例，请在需求点或测试用例列表中核对。'
  }
  watch(() => demo.searchRequested, () => document.querySelector('main input[type="search"], input[type="search"]')?.focus())

  async function run(status, operation) {
    if (pending.value) return
    pending.value = true
    message.value = status
    try {
      await operation()
      if (message.value === status) message.value = ''
    } catch (error) {
      message.value = error.message
    } finally {
      pending.value = false
    }
  }

  function suitePath(suffix) {
    return '/suites/' + demo.suiteId + suffix
  }
  function projectPath(suffix) {
    return '/projects/' + demo.projectId + suffix
  }

  async function refreshSuggestions() {
    if (preview || !demo.suite) return
    await run('正在生成优化建议…', async () => {
      plan.value = await api(suitePath('/plans'), { method: 'POST', data: { revision: demo.suite.revision } })
      suggestions.value = plan.value.suggestions.map(item => ({
        ...item, decision: '', label: { add: '新增', modify: '修改', remove: '删除' }[item.kind],
      }))
    })
  }
  if (screen === 'Optimize' && !preview) onMounted(refreshSuggestions)

  function openDialog(title, fields, handler, options = {}) {
    for (const key of Object.keys(form)) delete form[key]
    Object.assign(form, options.values)
    dialog.value = { title, fields, handler, action: options.action || '确认', description: options.description }
  }
  function closeDialog() {
    if (!dialog.value?.busy) dialog.value = null
  }
  async function submitDialog() {
    const current = dialog.value
    if (!current || current.busy) return
    current.busy = true
    current.error = ''
    try {
      await current.handler()
      if (dialog.value === current) dialog.value = null
    } catch (error) {
      current.error = error.message
      current.busy = false
    }
  }
  function submitLogin(event) {
    const [account, password] = event.target.querySelectorAll('input')
    if (!account.value.trim()) return
    if (!preview) {
      return run('正在登录…', async () => {
        setUser(await api('/auth/login', { method: 'POST', data: { account: account.value, password: password.value } }))
        await loadHealth()
        const next = route.query.next
        if (typeof next === 'string' && /^\/(projects|dashboard|members|suites|generate|cases|project-cases|report|optimize|versions)(?:\?|$)/.test(next)) {
          await router.replace(next)
        } else await go('projects')
      })
    }
    if (accountName.value) demo.account = accountName.value
    go('projects')
  }
  function submitRegister(event) {
    const [account, name, password, confirmation, invite] = event.target.querySelectorAll('input')
    const minimum = preview ? 8 : live.registrationMinPasswordLength
    if (Array.from(password.value).length < minimum || password.value !== confirmation.value) {
      message.value = '请输入至少 ' + minimum + ' 个字符的密码，并确认两次输入一致。'
      return
    }
    if (!preview) {
      return run('正在创建账号…', async () => {
        await api('/auth/register', { method: 'POST', data: {
          account: account.value, name: name.value, password: password.value, inviteCode: invite?.value || '',
        } })
        event.target.reset()
        authTab.value = 'login'
        message.value = '账号已创建，请登录。'
      })
    }
    accountName.value = name.value.trim()
    event.target.reset()
    authTab.value = 'login'
    message.value = '演示账号已创建，请返回登录。'
  }
  function enterProject(id) {
    openProject(id)
    go('dashboard')
  }
  function enterSuite(suite, page) {
    demo.suiteId = suite.id
    go(page || (suite.score != null && suite.score !== '' ? 'cases' : 'report'))
  }
  function renameSuite(suite) {
    openDialog('重命名用例集', [field('title', '用例集名称', { required: true })], async () => {
      const title = form.title.trim()
      if (!title || Array.from(title).length > SUITE_NAME_LIMIT) throw new Error('请输入 1–' + SUITE_NAME_LIMIT + ' 个字符的用例集名称。')
      if (preview) Object.assign(suite, { title, updated: now() })
      else Object.assign(suite, await api('/suites/' + suite.id, { method: 'PATCH', data: { title } }))
      message.value = '已更新用例集名称。'
    }, { values: { title: suite.title }, action: '保存名称', description: '名称最多 ' + SUITE_NAME_LIMIT + ' 个字符。' })
  }
  function chooseCase(test) {
    editing.value = { ...test }
    editorOpen.value = true
  }
  function saveCase() {
    const test = { ...editing.value, title: editing.value.title.trim() }
    if (!test.title) { message.value = '请填写用例标题。'; return }
    if (!preview) {
      return run('正在保存工作稿…', async () => {
        const suffix = '/cases' + (test.id ? '/' + test.id : '')
        const result = await api(suitePath(suffix), {
          method: test.id ? 'PUT' : 'POST', data: { ...test, revision: demo.suite.revision },
        })
        syncSuite(result)
        editing.value = { ...(test.id ? result.cases.find(item => item.id === test.id) : result.cases.at(-1)) }
        message.value = '已保存至工作稿，可重新评估。'
      })
    }
    const index = demo.cases.findIndex(item => item.id === test.id)
    if (index === -1) {
      const lastNumber = Math.max(0, ...demo.cases.map(item => Number(item.id.slice(3))))
      test.id = formatCaseId(lastNumber + 1)
      ;(demo.casesBySuite[demo.suiteId] ||= []).push(test)
    } else {
      demo.cases.splice(index, 1, test)
    }
    editing.value = { ...test }
    demo.dirtySuites[demo.suiteId] = true
    message.value = '已保存至工作稿，可重新评估。'
  }
  function editPoint(point) {
    openDialog(point ? '编辑需求点' : '手动补充需求点', [field('text', '需求描述', { required: true, multiline: true })], () => {
      const text = form.text.trim()
      if (!text) throw new Error('请输入需求描述。')
      if (point) point.text = text
      else {
        const lastNumber = Math.max(0, ...points.value.map(item => Number(item.id.slice(4))))
        points.value.push({ id: 'REQ-' + String(lastNumber + 1).padStart(2, '0'), text })
      }
    }, { values: { text: point?.text || '' } })
  }
  function setRequirements(text) {
    points.value = text.split(/[\n。；]+/).map(line => line.trim()).filter(Boolean)
      .map((line, index) => ({ id: 'REQ-' + String(index + 1).padStart(2, '0'), text: line }))
  }
  function pasteRequirements() {
    openDialog('粘贴需求文本', [field('text', '原始需求', { required: true, multiline: true })], async () => {
      const text = form.text.trim()
      if (!text) throw new Error('请输入需求文本。')
      await analyzeText(text)
      sourceText.value = text
      sourceName.value = '粘贴文本需求'
    }, { values: { text: sourceText.value }, action: '提取需求点' })
  }
  function selectFile() {
    openDialog('上传需求文件', [field('file', 'Word 或文字版 PDF', { type: 'file', accept: '.docx,.pdf' })], async () => {
      if (!/\.(docx|pdf)$/i.test(form.file?.name || '')) throw new Error('请选择 .docx 或 .pdf 文件。')
      if (!preview) {
        const data = new FormData()
        data.append('upload', form.file)
        const result = await api(projectPath('/documents'), { method: 'POST', data })
        sourceName.value = result.source
        if (!suiteName.value.trim()) suiteName.value = Array.from(result.source.replace(/\.(docx|pdf)$/i, '').trim()).slice(0, SUITE_NAME_LIMIT).join('')
        sourceText.value = result.text
        points.value = []
        await analyzeText(result.text)
        return
      }
      sourceName.value = form.file.name
      sourceText.value = ''
      points.value = []
      message.value = '文件已选取。文档解析接入后端后可用，当前可粘贴文档文字继续。'
    }, { action: '确认文件' })
  }
  async function analyzeText(text) {
    if (preview) setRequirements(text)
    else {
      const result = await api(projectPath('/analyze'), { method: 'POST', data: { text } })
      points.value = result.points
      testTypes.value = result.types
    }
  }
  async function generate() {
    if (pending.value) return
    const title = suiteName.value.trim()
    if (!title) {
      message.value = '请先填写上方的「用例集名称」。'
      return
    }
    if (Array.from(title).length > SUITE_NAME_LIMIT) {
      message.value = '用例集名称最多 ' + SUITE_NAME_LIMIT + ' 个字符。'
      return
    }
    if (!points.value.length) {
      message.value = '请先确认至少一个需求点。'
      return
    }
    if (!testTypes.value.length) {
      message.value = '请选择至少一种测试类型。'
      return
    }
    generatedCases.value = []
    return run(preview ? '正在生成演示用例…' : '正在等待首条测试用例，生成后将逐条显示。', async () => {
      if (preview) {
        await waitForPreview()
        createSuite(title, sourceName.value, points.value, testTypes.value)
      } else {
        generationController = new AbortController()
        try {
          const result = await generateSuiteStream(demo.projectId, {
            title, source: sourceName.value || '手工录入需求点',
            text: sourceText.value || points.value.map(point => point.text).join('\n'),
            points: points.value, types: testTypes.value,
          }, test => {
            generatedCases.value.push(test)
            message.value = '已生成 ' + generatedCases.value.length + ' 条，正在继续生成。'
          }, generationController.signal)
          syncSuite(result)
        } finally {
          generationController = undefined
        }
      }
      await go('cases')
    })
  }
  async function runEvaluation() {
    const version = activeVersion.value
    if (!version && !demo.cases.length) { message.value = '请先生成或添加测试用例。'; return }
    if (!preview) {
      const suiteId = demo.suiteId
      const routeName = route.name
      const path = suitePath(version ? '/versions/' + version.number + '/evaluate' : '/evaluate')
      const payload = version ? undefined : { revision: demo.suite.revision }
      return run(version ? '正在启动正式版本评估…' : '正在启动工作稿评估…', async () => {
        const result = await evaluateSuiteStream(path, payload, ({ stage, done, total }) => {
          if (stage === 'requirements') message.value = '正在拆解需求验收条件：' + done + ' / ' + total + ' 个需求点。'
          if (stage === 'cases') message.value = '正在核对用例证据：' + done + ' / ' + total + ' 条关联用例。'
          if (stage === 'scoring') message.value = '正在汇总五维得分并保存报告…'
        })
        if (demo.suiteId !== suiteId || route.name !== routeName) return
        syncSuite(result)
        message.value = '评估完成，质量报告已更新。'
        if (screen !== 'Report') await go('report')
      })
    }
    message.value = '正在评估工作稿…'
    await waitForPreview()
    const result = previewEvaluation(demo.cases, demo.points)
    demo.reportsBySuite[demo.suiteId] = result
    demo.suite.score = total(result.scores)
    demo.suite.caseCount = demo.cases.length
    demo.dirtySuites[demo.suiteId] = false
    if (demo.versions.length === 1 && !demo.versions[0].scores) Object.assign(demo.versions[0], result)
    if (screen !== 'Report') go('report')
    else message.value = '工作稿演示评估已完成。'
  }
  function submitOptimization() {
    if (!accepted.value.length) { message.value = '请先采纳至少一项建议。'; return }
    openDialog('提交优化并复评', [], async () => {
      if (!preview) {
        if (!plan.value) throw new Error('请先生成优化建议。')
        syncSuite(await api(suitePath('/plans/' + plan.value.id + '/apply'), {
          method: 'POST', data: { accepted: accepted.value.map(item => item.id) },
        }))
        await go('versions')
        return
      }
      await waitForPreview()
      const isExample = demo.suiteId === 'checkout'
      if (isExample && accepted.value.some(item => item.id === 'add') && !demo.cases.some(test => test.id === 'TC-049')) {
        demo.cases.push({ ...emptyCase(), id: 'TC-049', title: '双端并发退款幂等校验', type: '边界', point: 'REQ-04',
          setup: '订单已支付', data: '¥128.00', steps: '在两个客户端同时提交退款确认。', expected: '只有一笔退款被受理。' })
      }
      if (isExample && accepted.value.some(item => item.id === 'modify')) {
        const test = demo.cases.find(item => item.id === 'TC-022')
        if (test) test.expected = '提示银行卡余额不足，支付按钮恢复可点击。'
      }
      if (accepted.value.some(item => item.id === 'remove')) {
        demo.casesBySuite[demo.suiteId] = demo.cases.filter(test => test.id !== 'TC-031')
      }
      const result = previewEvaluation(demo.cases, demo.points)
      const next = { id: 'V' + (demo.versions.length + 1) + '.0', source: '采纳 ' + accepted.value.length + ' 条建议后复评', ...result }
      demo.versions.push(next)
      demo.suite.version = next.id
      demo.suite.score = total(next.scores)
      demo.reportsBySuite[demo.suiteId] = result
      demo.dirtySuites[demo.suiteId] = false
      go('versions')
    }, { description: '已采纳 ' + accepted.value.length + ' 项，已拒绝 ' + rejected.value.length + ' 项。本次复评只应用已采纳项。', action: '确认并复评' })
  }
  function addMember() {
    if (demo.project.role !== '项目管理者') return
    const account = memberAccount.value.trim()
    if (!account || demo.members.some(member => member.account === account)) {
      message.value = account ? '该账号已在项目中。' : '请输入成员账号。'
      return
    }
    if (!preview) {
      return run('正在添加成员…', async () => {
        await api(projectPath('/members'), { method: 'POST', data: { account, role: memberRole.value === '项目管理者' ? 'manager' : 'tester' } })
        await loadProject()
        memberAccount.value = ''
      })
    }
    ;(demo.membersByProject[demo.projectId] ||= []).push({ account, name: account.split('@')[0], role: memberRole.value, joined: now() })
    memberAccount.value = ''
    message.value = '演示成员已添加。'
  }
  function changeMember(member, remove) {
    const managers = demo.members.filter(item => item.role === '项目管理者').length
    if (member.role === '项目管理者' && managers === 1) return
    openDialog(remove ? '移除成员' : '调整角色', [], async () => {
      if (!preview) {
        await api(projectPath('/members/' + member.id), { method: remove ? 'DELETE' : 'PATCH',
          data: remove ? undefined : { role: member.roleKey === 'manager' ? 'tester' : 'manager' } })
        await loadProject()
        return
      }
      if (remove) demo.membersByProject[demo.projectId] = demo.members.filter(item => item !== member)
      else member.role = member.role === '项目管理者' ? '测试人员' : '项目管理者'
    }, { description: '成员：' + member.name + '（' + member.account + '）。' })
  }
  function act(event) {
    const element = event.currentTarget
    const label = element.textContent.trim()
    if (element.id === 'tab-login' || element.id === 'tab-register') {
      authTab.value = element.id.slice(4)
      message.value = ''
    } else if (element.ariaLabel === '切换密码可见性') showPassword.value = !showPassword.value
    else if (label.includes('创建项目')) {
      openDialog('创建项目', [field('title', '项目名称', { required: true }), field('description', '项目简介', { multiline: true })], async () => {
        if (!form.title.trim()) throw new Error('请输入项目名称。')
        if (!preview) {
          const project = await api('/projects', { method: 'POST', data: { title: form.title.trim(), description: form.description?.trim() || '' } })
          demo.projects.unshift(project)
          demo.projectId = project.id
          demo.suiteId = ''
          await go('dashboard')
          return
        }
        createProject(form.title.trim(), form.description?.trim() || '')
        go('dashboard')
      }, { action: '创建项目' })
    } else if (label.includes('重新提取需求点')) {
      if (sourceText.value) return run('正在提取需求点…', () => analyzeText(sourceText.value))
      else if (sourceName.value === sampleSource) points.value = demoPoints.map(point => ({ ...point }))
      else message.value = '请粘贴可读取的需求文本。'
    } else if (label.includes('手动补充需求点')) editPoint()
    else if (label.includes('新增用例')) chooseCase(emptyCase())
    else if (label.includes('保存至工作稿')) saveCase()
    else if (label.includes('放弃修改')) {
      editing.value = { ...(demo.cases.find(test => test.id === editing.value.id) || emptyCase()) }
      editorOpen.value = false
    } else if (label.includes('删除用例')) {
      if (!editing.value.id) return
      openDialog('删除用例', [], async () => {
        if (!preview) {
          const result = await api(suitePath('/cases/' + editing.value.id + '?revision=' + demo.suite.revision), { method: 'DELETE' })
          syncSuite(result)
          editing.value = emptyCase()
          editorOpen.value = false
          return
        }
        demo.casesBySuite[demo.suiteId] = demo.cases.filter(test => test.id !== editing.value.id)
        demo.dirtySuites[demo.suiteId] = true
        editing.value = emptyCase()
        editorOpen.value = false
      }, { description: '删除工作稿中的 ' + editing.value.id + '「' + editing.value.title + '」。' })
    } else if (label.includes('提交已采纳项并复评')) submitOptimization()
    else if (label.includes('导出') && (label.includes('PDF') || label.includes('Excel'))) {
      const pdf = label.includes('PDF')
      const extension = pdf ? 'pdf' : 'xlsx'
      if (!preview) {
        const version = screen === 'Versions' ? comparedTo.value : activeVersion.value
        return run('正在生成文件…', () => download(suitePath('/export/' + extension + (version ? '?version=' + version.number : '')), '用例报告.' + extension))
      }
      if (pdf) window.print()
      else exportCases(demo.cases, demo.suite?.title || '测试用例')
    }
    else if (element.ariaLabel === '复制看板链接') navigator.clipboard?.writeText(location.href)
    else if (label.includes('确认添加')) addMember()
    else if (label.includes('添加成员')) document.querySelector('input[placeholder^="输入成员"]')?.focus()
    else if (screen === 'Dashboard' && element.querySelector('.material-symbols-outlined')?.textContent === 'auto_awesome') go('report')
  }
  return {
    act, go, demo, authTab, showPassword, submitLogin, submitRegister, message, dialog, closeDialog, submitDialog, form,
    points, testTypes, types, suiteName, sourceName, sourceText, pasteRequirements, selectFile, editPoint, generate, generatedCases,
    search, filter, typeFilter, pointFilter, projects, suites, cases, enterProject, enterSuite, renameSuite,
    editing, editorOpen, chooseCase, report, isDefaultReport, dimensions, total, runEvaluation,
    memberAccount, memberRole, changeMember, suggestions, accepted, rejected,
    fromVersion, toVersion, comparedFrom, comparedTo, activeVersion, differences,
    preview, live, pending, filteredSuggestions, refreshSuggestions,
  }
}

function exportCases(cases, title) {
  if (!cases.length) return
  const rows = [['编号', '标题', '类型', '需求点', '前置条件', '测试数据', '操作步骤', '预期结果'],
    ...cases.map(test => ['id', 'title', 'type', 'point', 'setup', 'data', 'steps', 'expected'].map(key => test[key]))]
  const escape = value => String(value ?? '').replace(/[&<>]/g, character => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[character])
  const cells = rows.map(row => '<Row>' + row.map(value => '<Cell><Data ss:Type="String">' + escape(value) + '</Data></Cell>').join('') + '</Row>').join('')
  const xml = '<?xml version="1.0" encoding="UTF-8"?><?mso-application progid="Excel.Sheet"?>' +
    '<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">' +
    '<Worksheet ss:Name="测试用例"><Table>' + cells + '</Table></Worksheet></Workbook>'
  const url = URL.createObjectURL(new Blob([xml], { type: 'application/vnd.ms-excel;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = title.replace(/[<>:"/\\|?*]/g, '_') + '.xml'
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

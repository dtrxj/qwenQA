import { reactive } from 'vue'

export const types = ['功能', '边界', '异常', '安全', '性能']
export const SUITE_NAME_LIMIT = 24
export const dimensions = ['需求覆盖率', '完整性', '可追溯性', '规范性', '冗余度']
const weights = [0.30, 0.25, 0.20, 0.15, 0.10]
export const total = scores => scores.reduce((score, value, index) => score + value * weights[index], 0).toFixed(1)

export const demoPoints = [
  { id: 'REQ-01', text: '支持余额与银行卡组合扣款，余额不足时自动计算差额并由银行卡补足。' },
  { id: 'REQ-02', text: '满 100 元可用优惠券校验，禁止与限时立减活动叠加使用。' },
  { id: 'REQ-03', text: '订单取消或 15 分钟超时未支付时，自动释放并退还已锁定优惠券。' },
  { id: 'REQ-04', text: '支付回调网络超时或重复通知时保证幂等性，防止重复扣款或重复发券。' },
]
const featuredCases = [
  { id: 'TC-001', title: '余额充足时使用快捷支付成功扣款', type: '功能', point: 'REQ-01', expected: '扣款成功，订单状态变为已支付。' },
  { id: 'TC-002', title: '订单实付刚好满 100.00 元核销优惠券', type: '边界', point: 'REQ-02', expected: '满足满减条件并成功核销优惠券。' },
  { id: 'TC-003', title: '余额与银行卡组合扣款差额自动计算', type: '功能', point: 'REQ-01', setup: '账号有可用余额，并已绑定有效储蓄卡', data: '余额 ¥40.00，订单金额 ¥128.00', steps: '1. 进入收银台并勾选「优先使用账户余额」\n2. 选择储蓄卡作为补充支付方式并点击确认支付\n3. 输入支付密码完成验证', expected: '余额扣减 ¥40.00，银行卡扣款 ¥88.00，订单状态变为「已支付」且流水记录两笔明细。' },
  { id: 'TC-004', title: '支付回调网络超时重复通知幂等拦截', type: '异常', point: 'REQ-04', expected: '重复回调仅处理一次。' },
  { id: 'TC-005', title: '15 分钟超时关单自动释放锁定优惠券', type: '边界', point: 'REQ-03', expected: '订单关闭并退还已锁定的优惠券。' },
]
const demoCases = featuredCases.map(item => ({
  setup: '已创建测试订单', data: '订单金额 ¥128.00', steps: '按需求执行操作并记录实际结果', ...item,
}))
const suiteTitle = '收银台组合支付与优惠券核销'
const projectRows = [
  { id: 'payment', title: '订单支付中心重构 V2', description: '涵盖收银台组合支付、分期扣款、超时关单及异步退款通知核心链路测试。', role: '项目管理者', updated: '10 分钟前更新', suites: 3, cases: 112, members: 4, score: '88.7' },
  { id: 'identity', title: '企业统一身份认证门户', description: '支持 SSO 单点登录、MFA 多因素校验、会话续期与 RBAC 角色权限核验。', role: '测试人员', updated: '2 小时前更新', suites: 2, cases: 64, members: 3, score: '84.2' },
  { id: 'warehouse', title: '智能仓储波次调度台', description: '拣货波次规则配置、库存锁定并发边界与异常缺货拆单自动化回归验证。', role: '项目管理者', updated: '昨天 18:40', suites: 4, cases: 138, members: 6, score: '待评估' },
]
export const exampleSuites = [
  { id: 'checkout', title: suiteTitle, source: '收银台需求规格说明书_v2.4.docx', pointsCount: 24, caseCount: 48, version: 'V2.0', score: '88.7', updated: '2026-12-02 14:30' },
  { id: 'refund', title: '异步退款与对账补偿链路', source: '退款中心PRD.pdf', pointsCount: 16, caseCount: 38, version: 'V1.0', score: '', updated: '2026-12-02 11:05' },
  { id: 'installment', title: '分期免息与风控拦截策略', source: '粘贴文本需求', pointsCount: 12, caseCount: 26, version: 'V1.0', score: '82.6', updated: '2026-12-01 17:45' },
]
export const sampleVersions = [
  { id: 'V1.0', scores: [83.3, 80, 78.5, 86, 90], source: '首次需求提取与生成', time: '2026-12-01 16:20 · 张敏', caseCount: 47, covered: 20, pointsCount: 24 },
  { id: 'V2.0', scores: [91.7, 88, 85, 86.5, 92], source: '采纳 2 条优化建议后复评', time: '2026-12-02 14:30 · 林薇', caseCount: 48, covered: 22, pointsCount: 24 },
]
export const demo = reactive({
  account: '林薇',
  searchRequested: 0,
  projects: projectRows,
  projectId: 'payment',
  suiteId: 'checkout',
  suitesByProject: { payment: exampleSuites },
  casesBySuite: { checkout: demoCases },
  pointsBySuite: { checkout: demoPoints },
  versionsBySuite: { checkout: sampleVersions },
  reportsBySuite: {},
  dirtySuites: { checkout: true },
  membersByProject: {
    payment: [
      { name: '林薇', account: 'lin.wei@company.cn', role: '项目管理者', joined: '2026-11-18 10:15' },
      { name: '张敏', account: 'zhang.min@company.cn', role: '测试人员', joined: '2026-11-19 14:22' },
      { name: '周凯', account: 'zhou.kai@company.cn', role: '测试人员', joined: '2026-11-21 09:05' },
      { name: '赵晴', account: 'zhao.qing@company.cn', role: '测试人员', joined: '2026-11-28 16:50' },
    ],
  },
  get project() { return this.projects.find(project => project.id === this.projectId) || this.projects[0] },
  get suites() { return this.suitesByProject[this.projectId] || [] },
  get suite() { return this.suites.find(suite => suite.id === this.suiteId) },
  get cases() { return this.casesBySuite[this.suiteId] || [] },
  get points() { return this.pointsBySuite[this.suiteId] || [] },
  get versions() { return this.versionsBySuite[this.suiteId] || [] },
  get members() { return this.membersByProject[this.projectId] || [] },
})

export function createProject(title, description) {
  const project = { id: crypto.randomUUID(), title, description, role: '项目管理者', updated: '刚刚更新', suites: 0, cases: 0, members: 1, score: '待评估' }
  demo.projects.unshift(project)
  demo.membersByProject[project.id] = [{ name: demo.account, account: '当前演示账号', role: '项目管理者', joined: now() }]
  openProject(project.id)
}

export function openProject(id) {
  demo.projectId = id
  demo.suiteId = demo.suites[0]?.id || ''
}

export function createSuite(title, source, points, selectedTypes) {
  const id = crypto.randomUUID()
  const cases = points.flatMap(point => selectedTypes.map(type => ({
    id: '', title: `${point.text} · ${type}验证`, type, point: point.id, setup: '', data: '', steps: '', expected: '',
  })))
  cases.forEach((test, index) => { test.id = formatCaseId(index + 1) })
  const suite = { id, title, source, pointsCount: points.length, caseCount: cases.length, version: 'V1.0', score: '', updated: now() }
  demo.suitesByProject[demo.projectId] = [suite, ...demo.suites]
  demo.casesBySuite[id] = cases
  demo.pointsBySuite[id] = points.map(point => ({ ...point }))
  demo.versionsBySuite[id] = [{ id: 'V1.0', scores: null, source: '首次需求提取与生成', time: now(), pointsCount: points.length, caseCount: cases.length }]
  demo.suiteId = id
}

export const formatCaseId = number => `TC-${String(number).padStart(3, '0')}`
export const now = () => new Date().toLocaleString('sv-SE').slice(0, 16)
export const waitForPreview = () => new Promise(resolve => setTimeout(resolve, 350))

export function previewEvaluation(cases, points) {
  const linked = new Set(points.map(point => point.id))
  const covered = new Set(cases.filter(test => linked.has(test.point) && test.steps?.trim() && test.expected?.trim()).map(test => test.point))
  const filled = cases.filter(test => ['title', 'setup', 'data', 'steps', 'expected'].every(field => test[field]?.trim()))
  const traceable = cases.filter(test => linked.has(test.point))
  const validIds = cases.filter(test => /^TC-\d+$/.test(test.id))
  const unique = new Set(cases.map(test => test.title.trim()))
  const ratio = (value, count) => count ? Math.round(value * 1000 / count) / 10 : 0
  const issues = [
    ...points.filter(point => !covered.has(point.id)).map(point => ({ id: point.id, dimension: 0, title: '需求点缺少可验证的用例', detail: point.text })),
    ...cases.filter(test => !filled.includes(test)).map(test => ({ id: test.id, dimension: 1, title: '执行信息需要补充', detail: test.title })),
    ...cases.filter(test => !traceable.includes(test)).map(test => ({ id: test.id, dimension: 2, title: '未关联有效需求点', detail: test.title })),
    ...cases.filter(test => !validIds.includes(test)).map(test => ({ id: test.id, dimension: 3, title: '编号需要统一', detail: test.title })),
    ...cases.filter((test, index) => cases.findIndex(other => other.title.trim() === test.title.trim()) !== index)
      .map(test => ({ id: test.id, dimension: 4, title: '用例标题重复', detail: test.title })),
  ]
  return {
    scores: [ratio(covered.size, points.length), ratio(filled.length, cases.length), ratio(traceable.length, cases.length), ratio(validIds.length, cases.length), ratio(unique.size, cases.length)],
    covered: covered.size, pointsCount: points.length, caseCount: cases.length, issues, time: now(),
  }
}

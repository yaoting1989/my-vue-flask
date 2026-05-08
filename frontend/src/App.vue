<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { Bar, Doughnut } from 'vue-chartjs'
import {
  Chart as ChartJS, CategoryScale, LinearScale, BarElement, ArcElement,
  PointElement, LineElement, Title, Tooltip, Legend, Filler
} from 'chart.js'
import ChartDataLabels from 'chartjs-plugin-datalabels'

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, PointElement, LineElement, Title, Tooltip, Legend, Filler, ChartDataLabels)
ChartJS.defaults.color = '#86909c'
ChartJS.defaults.borderColor = 'rgba(0,0,0,0.06)'

const centerTextPlugin = {
  id: 'centerText',
  beforeDraw(chart) {
    const { width, height, ctx, data } = chart
    ctx.save()
    const meta = chart.getDatasetMeta(0)
    if (!meta || !meta.data || !meta.data[0]) return
    const center = meta.data[0].getCenterPoint()
    const total = data.datasets[0].data.reduce((a, b) => a + b, 0)
    const expense = data.datasets[0].data[1] || 0
    const pct = total > 0 ? (expense / total * 100).toFixed(0) : '0'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.font = '700 22px -apple-system, sans-serif'
    ctx.fillStyle = '#1d2129'
    ctx.fillText(pct + '%', center.x, center.y - 6)
    ctx.font = '400 11px -apple-system, sans-serif'
    ctx.fillStyle = '#86909c'
    ctx.fillText('支出占比', center.x, center.y + 18)
    ctx.restore()
  }
}
ChartJS.register(centerTextPlugin)

const API = '/api'
const activeTab = ref('dashboard')
const manageTab = ref('category')
const recordType = ref('expense')
const amount = ref('')
const selectedDate = ref(new Date().toISOString().split('T')[0])
const selectedCategory = ref('')
const selectedAccount = ref('')
const toAccount = ref('')
const selectedMember = ref('')
const note = ref('')
const submitting = ref(false)

const records = ref([])
const categories = ref([])
const accounts = ref([])
const members = ref([])
const stats = ref({})
const budgets = ref([])
const newCatName = ref('')
const newCatType = ref('expense')
const newCatIcon = ref('📌')
const newCatColor = ref('#165dff')
const newAccName = ref('')
const newAccType = ref('cash')
const budgetEdit = ref({})
const logs = ref([])
const logLevel = ref('')
const logLines = ref(100)
const autoRefresh = ref(null)
const backups = ref([])
const showToast = ref(false)
const toastMessage = ref('')
const toastType = ref('success')
const sidebarCollapsed = ref(false)
const showExport = ref(false)

// Bill filters
const filterType = ref('')
const filterAccount = ref('')
const filterCategory = ref('')
const filterPeriod = ref('this_month')

const navItems = [
  { id: 'dashboard', icon: '◉', label: '总览' },
  { id: 'record', icon: '✎', label: '记账' },
  { id: 'list', icon: '☰', label: '账单' },
  { id: 'stats', icon: '▤', label: '统计' },
  { id: 'manage', icon: '⚙', label: '管理' }
]
const quickAmounts = [100, 200, 500, 1000]

const fetchData = async () => {
  try {
    const [catRes, accRes, memRes, recRes, statsRes, budRes] = await Promise.all([
      fetch(`${API}/categories`), fetch(`${API}/accounts`), fetch(`${API}/members`),
      fetch(`${API}/transactions`), fetch(`${API}/stats`), fetch(`${API}/budgets`)
    ])
    categories.value = await catRes.json()
    accounts.value = await accRes.json()
    members.value = await memRes.json()
    records.value = await recRes.json()
    stats.value = await statsRes.json()
    budgets.value = await budRes.json()
    budgets.value.forEach(b => { budgetEdit.value[b.category_id] = b.budget_amount || 0 })
  } catch (e) { console.error(e) }
}

const fetchFilteredRecords = async () => {
  const params = new URLSearchParams()
  if (filterType.value) params.set('type', filterType.value)
  if (filterAccount.value) params.set('account_id', filterAccount.value)
  if (filterCategory.value) params.set('category_id', filterCategory.value)
  const now = new Date()
  if (filterPeriod.value === 'this_month')
    params.set('start_date', `${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,'0')}-01`)
  else if (filterPeriod.value === 'last_30') {
    const d = new Date(now); d.setDate(d.getDate()-30); params.set('start_date', d.toISOString().split('T')[0])
  }
  try { const res = await fetch(`${API}/transactions?${params}`); records.value = await res.json() }
  catch(e) { console.error(e) }
}

const resetFilters = () => { filterType.value=''; filterAccount.value=''; filterCategory.value=''; filterPeriod.value='this_month'; fetchFilteredRecords() }

const filteredSummaries = computed(() => {
  let income = 0, expense = 0
  records.value.forEach(r => { if (r.type==='income') income+=r.amount; else if (r.type==='expense') expense+=r.amount })
  return { income, expense, net: income - expense }
})

// === Charts ===
const expenseByCategory = computed(() => {
  const map = {}
  records.value.filter(r=>r.type==='expense').forEach(r => {
    const cat = categories.value.find(c=>c.id===r.category_id)
    const name = cat ? `${cat.icon||''} ${cat.name}` : '未分类'
    map[name] = (map[name]||0) + r.amount
  })
  let entries = Object.entries(map).sort((a,b)=>b[1]-a[1])
  if (entries.length > 5) {
    const top5 = entries.slice(0,5); const other = entries.slice(5).reduce((s,e)=>s+e[1],0)
    if (other>0) top5.push(['其他', other]); entries = top5
  }
  return entries
})

const barChartData = computed(() => ({
  labels: expenseByCategory.value.map(e=>e[0]),
  datasets: [{
    label: '支出', data: expenseByCategory.value.map(e=>e[1]),
    backgroundColor: expenseByCategory.value.map((_,i) =>
      i === expenseByCategory.value.length-1 ? 'rgba(134,144,156,0.5)' : 'rgba(220,38,38,0.7)'),
    borderRadius: 4, borderSkipped: false
  }]
}))

const barChartOptions = {
  responsive: true, maintainAspectRatio: false, indexAxis: 'y',
  plugins: {
    legend: { display: false },
    datalabels: {
      anchor: 'end', align: 'end', color: '#4e5969', font: { weight: '600', size: 11 },
      formatter: v => '¥' + v.toFixed(0)
    },
    tooltip: { backgroundColor: '#fff', titleColor: '#1d2129', bodyColor: '#4e5969', borderColor: '#e5e6eb', borderWidth: 1, callbacks: { label: ctx => ' ¥' + ctx.raw.toFixed(2) } }
  },
  scales: {
    x: { grid: { color: 'rgba(0,0,0,0.04)' }, ticks: { color: '#86909c', callback: v => '¥'+v.toFixed(0) } },
    y: { grid: { display: false }, ticks: { color: '#4e5969', font: { size: 12 } } }
  }
}

const doughnutData = computed(() => ({
  labels: ['收入', '支出'],
  datasets: [{
    data: [stats.value.this_month_income||0, stats.value.this_month_expense||0],
    backgroundColor: ['rgba(22,163,74,0.8)', 'rgba(220,38,38,0.8)'],
    borderColor: ['#fff', '#fff'], borderWidth: 3, hoverOffset: 8
  }]
}))

const doughnutOptions = {
  responsive: true, maintainAspectRatio: false,
  plugins: {
    legend: { position: 'bottom', labels: { color: '#4e5969', padding: 16, usePointStyle: true, font: { size: 12 } } },
    datalabels: { display: false },
    tooltip: { backgroundColor: '#fff', titleColor: '#1d2129', bodyColor: '#4e5969', borderColor: '#e5e6eb', borderWidth: 1, callbacks: { label: ctx => ' ' + ctx.label + ': ¥' + ctx.raw.toFixed(2) } }
  }, cutout: '75%'
}

const trendChartData = computed(() => {
  const trend = stats.value.trend || []
  const daily = {}
  trend.forEach(t => { if (!daily[t.date]) daily[t.date] = { income: 0, expense: 0 }; daily[t.date][t.type] = (daily[t.date][t.type]||0) + t.total })
  const sorted = Object.entries(daily).sort((a,b)=>a[0].localeCompare(b[0]))
  const labels = sorted.map(e=>e[0].slice(5))
  const incomeData = sorted.map(e=>e[1].income||0)
  const expenseData = sorted.map(e=>e[1].expense||0)
  const avg = expenseData.length > 0 ? expenseData.reduce((a,b)=>a+b,0)/expenseData.length : 0
  return {
    labels,
    datasets: [
      { label: '收入', data: incomeData, borderColor: '#16a34a', backgroundColor: 'rgba(22,163,74,0.06)', fill: true, tension: 0.4, pointRadius: 2, pointBackgroundColor: '#16a34a', pointBorderColor: '#fff', pointBorderWidth: 2, borderWidth: 2 },
      { label: '支出', data: expenseData, borderColor: '#dc2626', backgroundColor: 'rgba(220,38,38,0.06)', fill: true, tension: 0.4, pointRadius: 2, pointBackgroundColor: '#dc2626', pointBorderColor: '#fff', pointBorderWidth: 2, borderWidth: 2 },
      { label: '日均支出', data: Array(labels.length).fill(avg), borderColor: '#86909c', borderDash: [4,4], pointRadius: 0, borderWidth: 1.5 }
    ]
  }
})

const trendChartOptions = {
  responsive: true, maintainAspectRatio: false,
  plugins: {
    legend: { position: 'top', align: 'end', labels: { color: '#86909c', usePointStyle: true, padding: 12, font: { size: 11 } } },
    datalabels: { display: false },
    tooltip: { backgroundColor: '#fff', titleColor: '#1d2129', bodyColor: '#4e5969', borderColor: '#e5e6eb', borderWidth: 1, callbacks: { label: ctx => ' '+ctx.dataset.label+': ¥'+ctx.raw.toFixed(2) } }
  },
  scales: {
    x: { grid: { display: false }, ticks: { color: '#86909c', font: { size: 10 }, maxTicksLimit: 10 } },
    y: { grid: { color: 'rgba(0,0,0,0.04)' }, ticks: { color: '#86909c', callback: v => '¥'+v } }
  }
}

const monthlyChartData = computed(() => {
  const monthly = (stats.value.monthly||[]).slice().reverse()
  return {
    labels: monthly.map(m=>m.month),
    datasets: [
      { label: '收入', data: monthly.map(m=>m.income), backgroundColor: 'rgba(22,163,74,0.7)', borderRadius: 3 },
      { label: '支出', data: monthly.map(m=>m.expense), backgroundColor: 'rgba(220,38,38,0.7)', borderRadius: 3 }
    ]
  }
})

const monthlyChartOptions = {
  responsive: true, maintainAspectRatio: false,
  plugins: {
    legend: { position: 'top', align: 'end', labels: { color: '#86909c', usePointStyle: true, padding: 12, font: { size: 11 } } },
    datalabels: { display: false },
    tooltip: { backgroundColor: '#fff', titleColor: '#1d2129', bodyColor: '#4e5969', borderColor: '#e5e6eb', borderWidth: 1, callbacks: { label: ctx => ' '+ctx.dataset.label+': ¥'+ctx.raw.toFixed(2) } }
  },
  scales: {
    x: { grid: { display: false }, ticks: { color: '#86909c', font: { size: 10 } } },
    y: { grid: { color: 'rgba(0,0,0,0.04)' }, ticks: { color: '#86909c', callback: v => '¥'+v } }
  }
}

const filteredCategories = computed(() => {
  if (recordType.value === 'transfer') return []
  return categories.value.filter(c => c.type === recordType.value)
})

// === Forms ===
const transferError = computed(() => {
  if (recordType.value !== 'transfer') return ''
  if (selectedAccount.value && toAccount.value && selectedAccount.value === toAccount.value)
    return '转出和转入账户不能相同'
  return ''
})

const submitRecord = async () => {
  if (!amount.value || !selectedCategory.value || !selectedAccount.value) { toast('请填写完整信息', 'error'); return }
  if (recordType.value === 'transfer') {
    if (!toAccount.value) { toast('请选择转入账户', 'error'); return }
    if (selectedAccount.value === toAccount.value) { toast('转出和转入账户不能相同', 'error'); return }
  }
  submitting.value = true
  try {
    const res = await fetch(`${API}/transactions`, {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({
        type: recordType.value, amount: parseFloat(amount.value), date: selectedDate.value,
        category_id: selectedCategory.value, account_id: selectedAccount.value,
        to_account_id: recordType.value==='transfer'?toAccount.value:null,
        member_id: selectedMember.value||1, note: note.value
      })
    })
    if (res.ok) { amount.value=''; note.value=''; selectedCategory.value=''; toAccount.value=''; fetchData(); toast('记账成功！', 'success') }
  } catch(e) { toast('记账失败：'+e.message, 'error') }
  finally { submitting.value = false }
}

const addCategory = async () => {
  if (!newCatName.value) return
  try {
    await fetch(`${API}/categories`, { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({name:newCatName.value, type:newCatType.value, icon:newCatIcon.value, color:newCatColor.value}) })
    newCatName.value=''; toast('分类添加成功','success'); fetchData()
  } catch(e) { toast('添加失败','error') }
}

const deleteCategory = async (id) => {
  if (!confirm('确定删除此分类吗？')) return
  try { await fetch(`${API}/categories?id=${id}`, {method:'DELETE'}); toast('分类已删除','success'); fetchData() }
  catch(e) { toast('删除失败','error') }
}

const addAccount = async () => {
  if (!newAccName.value) return
  try {
    await fetch(`${API}/accounts`, { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({name:newAccName.value, type:newAccType.value, balance:0}) })
    newAccName.value=''; toast('账户添加成功','success'); fetchData()
  } catch(e) { toast('添加失败','error') }
}

const deleteAccount = async (id) => {
  if (!confirm('确定删除此账户吗？')) return
  try { await fetch(`${API}/accounts`, { method:'DELETE', headers:{'Content-Type':'application/json'}, body:JSON.stringify({id}) }); toast('账户已删除','success'); fetchData() }
  catch(e) { toast('删除失败','error') }
}

const toggleAccountStatus = async (id, current) => {
  const ns = current==='active'?'inactive':'active'
  try { await fetch(`${API}/accounts`, {method:'PATCH', headers:{'Content-Type':'application/json'}, body:JSON.stringify({id, status:ns}) }); fetchData() }
  catch(e) { toast('操作失败','error') }
}

const saveBudget = async (catId) => {
  const amt = budgetEdit.value[catId]||0
  try { await fetch(`${API}/budgets`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({category_id:catId, amount:amt}) }); toast('预算已保存','success'); fetchData() }
  catch(e) { toast('保存失败','error') }
}

// === Logs ===
const fetchLogs = async () => {
  try {
    const params = new URLSearchParams({lines: logLines.value})
    if (logLevel.value) params.set('level', logLevel.value)
    const res = await fetch(`${API}/logs?${params}`); logs.value = await res.json()
  } catch(e) { console.error(e) }
}
const clearLogs = async () => {
  if (!confirm('确定清空所有日志？')) return
  try { await fetch(`${API}/logs/clear`, {method:'POST'}); fetchLogs(); toast('日志已清空','success') }
  catch(e) { toast('清空失败','error') }
}
const startAutoRefresh = () => { if (autoRefresh.value) clearInterval(autoRefresh.value); autoRefresh.value = setInterval(fetchLogs, 5000) }
const stopAutoRefresh = () => { if (autoRefresh.value) { clearInterval(autoRefresh.value); autoRefresh.value = null } }

// === Backup ===
const fetchBackups = async () => {
  try { const res = await fetch(`${API}/backup/list`); backups.value = await res.json() }
  catch(e) { console.error(e) }
}
const createBackup = async () => {
  try { const res = await fetch(`${API}/backup`, {method:'POST'}); const d = await res.json(); if (d.success) { toast('备份成功','success'); fetchBackups() } else { toast('备份失败','error') } }
  catch(e) { toast('备份失败','error') }
}
const restoreBackup = async (name) => {
  if (!confirm(`确定恢复备份 ${name}？当前数据将被覆盖`)) return
  try { const res = await fetch(`${API}/backup/restore`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({name})}); const d = await res.json(); if (d.success) { toast('恢复成功，页面即将刷新','success'); setTimeout(()=>location.reload(),1500) } else { toast('恢复失败','error') } }
  catch(e) { toast('恢复失败','error') }
}

// === Export ===
const exportCSV = () => { window.open(`${API}/export?format=csv`, '_blank'); toast('导出成功','success') }

// === Utils ===
const toast = (msg, type='success') => { toastMessage.value=msg; toastType.value=type; showToast.value=true; setTimeout(()=>{showToast.value=false},2500) }
const getCategoryInfo = (id) => categories.value.find(c=>c.id===id)||{}
const getAccountName = (id) => { const a=accounts.value.find(a=>a.id===id); return a?a.name:'' }
const fmt = v => '¥'+(v||0).toFixed(2)
const timeAgo = (ts) => { if (!ts) return ''; const s = Math.floor((Date.now()-new Date(ts.replace(' ','T')).getTime())/1000); if (s<60) return '刚刚'; if (s<3600) return Math.floor(s/60)+'分钟前'; return Math.floor(s/3600)+'小时前' }

onMounted(() => { fetchData() })
onUnmounted(() => { if (autoRefresh.value) clearInterval(autoRefresh.value) })
</script>

<template>
  <div class="app-layout">
    <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="sidebar-header">
        <div class="logo"><span class="logo-icon">◈</span><span class="logo-text" v-show="!sidebarCollapsed">家庭财务</span></div>
        <button class="collapse-btn" @click="sidebarCollapsed = !sidebarCollapsed"><span v-show="!sidebarCollapsed">◀</span><span v-show="sidebarCollapsed">▶</span></button>
      </div>
      <nav class="nav-list">
        <button v-for="item in navItems" :key="item.id" class="nav-item" :class="{ active: activeTab===item.id }" @click="activeTab=item.id">
          <span class="nav-icon">{{ item.icon }}</span><span class="nav-label" v-show="!sidebarCollapsed">{{ item.label }}</span>
          <span v-if="activeTab===item.id && !sidebarCollapsed" class="nav-indicator"></span>
        </button>
      </nav>
      <div class="sidebar-footer" v-show="!sidebarCollapsed"><div class="footer-date">{{ new Date().toLocaleDateString('zh-CN', {year:'numeric',month:'long',day:'numeric'}) }}</div></div>
    </aside>

    <main class="main-area">
      <!-- Stats Cards -->
      <section class="stats-row">
        <div class="stat-card income-card">
          <div class="stat-icon-wrap income">↑</div>
          <div class="stat-body">
            <div class="stat-label">本月收入</div>
            <div class="stat-value income">{{ fmt(stats.this_month_income) }}</div>
            <div class="stat-change up"><span class="change-arrow">{{ (stats.income_change||0)>=0?'↑':'↓' }}</span> 环比 {{ Math.abs(stats.income_change||0).toFixed(1) }}%</div>
          </div>
        </div>
        <div class="stat-card expense-card">
          <div class="stat-icon-wrap expense">↓</div>
          <div class="stat-body">
            <div class="stat-label">本月支出</div>
            <div class="stat-value expense">{{ fmt(stats.this_month_expense) }}</div>
            <div class="stat-change" :class="(stats.expense_change||0)>0?'up':'down'"><span class="change-arrow">{{ (stats.expense_change||0)>0?'↑':'↓' }}</span> 环比 {{ Math.abs(stats.expense_change||0).toFixed(1) }}%</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrap net">◆</div>
          <div class="stat-body">
            <div class="stat-label">净收入</div>
            <div class="stat-value net">{{ fmt(stats.net_income) }}</div>
            <div class="stat-sub">累计结余</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrap assets">●</div>
          <div class="stat-body">
            <div class="stat-label">总资产</div>
            <div class="stat-value assets">{{ fmt(stats.total_assets) }}</div>
            <div class="stat-sub">{{ accounts.filter(a=>a.status!=='inactive').length }} 个账户</div>
          </div>
        </div>
      </section>

      <!-- Dashboard -->
      <template v-if="activeTab==='dashboard'">
        <section class="charts-row">
          <div class="chart-card">
            <div class="chart-header"><h3>支出分类 TOP5</h3></div>
            <div class="chart-body"><div v-if="expenseByCategory.length===0" class="chart-empty">暂无数据</div><Bar v-else :data="barChartData" :options="barChartOptions" /></div>
          </div>
          <div class="chart-card">
            <div class="chart-header"><h3>收支占比</h3></div>
            <div class="chart-body doughnut-wrap">
              <div v-if="!stats.this_month_income&&!stats.this_month_expense" class="chart-empty">暂无数据</div>
              <div v-else style="width:180px;height:180px"><Doughnut :data="doughnutData" :options="doughnutOptions" /></div>
            </div>
            <div class="budget-section" v-if="stats.budgets&&stats.budgets.length>0">
              <div v-for="b in stats.budgets.slice(0,3)" :key="b.category_id" class="budget-item">
                <div class="budget-head"><span>{{ b.icon }} {{ b.name }}</span><span class="budget-nums">{{ fmt(b.spent) }} / {{ fmt(b.budget) }}</span></div>
                <div class="budget-bar"><div class="budget-fill" :class="{over:b.spent>b.budget}" :style="{width:Math.min(b.spent/b.budget*100,100)+'%'}"></div></div>
              </div>
            </div>
          </div>
          <div class="chart-card wide">
            <div class="chart-header"><h3>近30天收支趋势</h3><span class="chart-badge">日均 {{ fmt((stats.trend||[]).filter(t=>t.type==='expense').reduce((s,t)=>s+t.total,0)/30) }}</span></div>
            <div class="chart-body"><div v-if="!stats.trend||stats.trend.length===0" class="chart-empty">暂无数据</div><Bar v-else :data="trendChartData" :options="trendChartOptions" /></div>
          </div>
        </section>
      </template>

      <!-- Content -->
      <section class="content-area">
        <!-- Record -->
        <div v-if="activeTab==='record'" class="tab-content">
          <h2 class="content-title">✎ 记一笔</h2>
          <div class="type-selector">
            <button v-for="t in [{id:'expense',label:'支出',icon:'↓'},{id:'income',label:'收入',icon:'↑'},{id:'transfer',label:'转账',icon:'↔'}]" :key="t.id" class="type-btn" :class="{active:recordType===t.id}" @click="recordType=t.id;selectedCategory='';toAccount=''">{{ t.icon }} {{ t.label }}</button>
          </div>
          <div class="form-grid">
            <div class="form-group">
              <label class="form-label">金额 <span class="required">*</span></label>
              <div class="input-wrap"><span class="input-prefix">¥</span><input v-model="amount" type="number" step="0.01" placeholder="0.00" class="form-input with-prefix" /></div>
              <div class="quick-amounts"><button v-for="v in quickAmounts" :key="v" class="quick-btn" :class="{active:amount==String(v)}" @click="amount=String(v)">¥{{ v }}</button></div>
            </div>
            <div class="form-group">
              <label class="form-label">日期 <span class="required">*</span></label>
              <input v-model="selectedDate" type="date" class="form-input" />
            </div>
            <div v-if="recordType!=='transfer'" class="form-group">
              <label class="form-label">分类 <span class="required">*</span></label>
              <select v-model="selectedCategory" class="form-input"><option value="" disabled>选择分类</option><option v-for="cat in filteredCategories" :key="cat.id" :value="cat.id">{{ cat.icon }} {{ cat.name }}</option></select>
            </div>
            <div class="form-group">
              <label class="form-label">{{ recordType==='transfer'?'转出账户':'账户' }} <span class="required">*</span></label>
              <select v-model="selectedAccount" class="form-input"><option value="" disabled>选择账户</option><option v-for="acc in accounts" :key="acc.id" :value="acc.id">{{ acc.name }} ({{ fmt(acc.balance) }})</option></select>
            </div>
            <div v-if="recordType==='transfer'" class="form-group">
              <label class="form-label">转入账户 <span class="required">*</span></label>
              <select v-model="toAccount" class="form-input" :class="{error:transferError}"><option value="" disabled>选择账户</option><option v-for="acc in accounts.filter(a=>a.id!=selectedAccount)" :key="acc.id" :value="acc.id">{{ acc.name }}</option></select>
              <div v-if="transferError" class="field-error">{{ transferError }}</div>
            </div>
            <div v-if="recordType!=='transfer'" class="form-group">
              <label class="form-label">成员</label>
              <select v-model="selectedMember" class="form-input"><option value="">选择成员</option><option v-for="mem in members" :key="mem.id" :value="mem.id">{{ mem.name }}</option></select>
            </div>
            <div class="form-group full-width">
              <label class="form-label">备注</label>
              <input v-model="note" placeholder="添加备注（可选）" class="form-input" />
            </div>
          </div>
          <button class="btn-primary" :class="{loading:submitting}" :disabled="submitting" @click="submitRecord">
            <span class="btn-icon" v-if="!submitting">✓</span><span class="spinner" v-if="submitting"></span>{{ submitting ? '提交中...' : '记一笔' }}
          </button>
        </div>

        <!-- List -->
        <div v-if="activeTab==='list'" class="tab-content">
          <div class="list-header">
            <h2 class="content-title" style="margin:0">☰ 账单</h2>
            <div class="list-actions">
              <button class="btn-text" @click="exportCSV">📥 导出CSV</button>
              <div class="filter-summary" v-if="records.length>0">
                <span>收入 <strong class="income">+{{ fmt(filteredSummaries.income) }}</strong></span><span class="divider">|</span>
                <span>支出 <strong class="expense">-{{ fmt(filteredSummaries.expense) }}</strong></span><span class="divider">|</span>
                <span>净 <strong :class="filteredSummaries.net>=0?'income':'expense'">{{ fmt(filteredSummaries.net) }}</strong></span>
                <span class="count-badge">{{ records.length }} 笔</span>
              </div>
            </div>
          </div>
          <div class="filter-bar">
            <select v-model="filterPeriod" @change="fetchFilteredRecords" class="filter-select"><option value="this_month">本月</option><option value="last_30">近30天</option><option value="all">全部</option></select>
            <select v-model="filterType" @change="fetchFilteredRecords" class="filter-select"><option value="">全部类型</option><option value="income">收入</option><option value="expense">支出</option><option value="transfer">转账</option></select>
            <select v-model="filterAccount" @change="fetchFilteredRecords" class="filter-select"><option value="">全部账户</option><option v-for="acc in accounts" :key="acc.id" :value="acc.id">{{ acc.name }}</option></select>
            <select v-model="filterCategory" @change="fetchFilteredRecords" class="filter-select"><option value="">全部分类</option><option v-for="cat in categories" :key="cat.id" :value="cat.id">{{ cat.icon }} {{ cat.name }}</option></select>
            <button class="btn-text" @click="resetFilters">↻ 重置</button>
          </div>
          <div v-if="records.length===0" class="empty-state"><div class="empty-icon">📋</div><div class="empty-text">暂无记录</div></div>
          <div v-for="record in records" :key="record.id" class="bill-item">
            <div class="bill-left">
              <div class="bill-icon-wrap" :class="record.type"><span>{{ {expense:'↓',income:'↑',transfer:'↔'}[record.type] }}</span></div>
              <div class="bill-info">
                <div class="bill-category">{{ (getCategoryInfo(record.category_id).icon||'') }} {{ getCategoryInfo(record.category_id).name||'未分类' }}</div>
                <div class="bill-meta">{{ record.date }} · {{ getAccountName(record.account_id) }}</div>
              </div>
            </div>
            <div class="bill-note-col" v-if="record.note"><span class="bill-note">{{ record.note }}</span></div>
            <div class="bill-amount" :class="record.type">{{ record.type==='expense'?'-':'+' }}{{ fmt(record.amount) }}</div>
          </div>
        </div>

        <!-- Stats -->
        <div v-if="activeTab==='stats'" class="tab-content">
          <h2 class="content-title">▤ 数据分析</h2>
          <div class="stats-grid">
            <div class="stats-card"><h3>月度收支趋势</h3><div style="height:260px"><div v-if="!stats.monthly||stats.monthly.length===0" class="chart-empty">暂无月度数据</div><Bar v-else :data="monthlyChartData" :options="monthlyChartOptions" /></div></div>
            <div class="stats-card"><h3>支出分类排行</h3><div style="height:260px"><div v-if="expenseByCategory.length===0" class="chart-empty">暂无数据</div><Bar v-else :data="barChartData" :options="barChartOptions" /></div></div>
          </div>
          <div class="stats-grid" style="margin-top:16px">
            <div class="stats-card"><h3>收支占比</h3><div style="height:240px;display:flex;align-items:center;justify-content:center"><div v-if="!stats.this_month_income&&!stats.this_month_expense" class="chart-empty">暂无数据</div><div v-else style="width:180px;height:180px"><Doughnut :data="doughnutData" :options="doughnutOptions" /></div></div></div>
            <div class="stats-card"><h3>预算执行</h3><div v-if="!stats.budgets||stats.budgets.length===0" class="chart-empty" style="height:240px">未设置预算</div><div v-else class="budget-list"><div v-for="b in stats.budgets" :key="b.category_id" class="budget-row"><div class="budget-head"><span>{{ b.icon }} {{ b.name }}</span><span class="budget-nums">{{ fmt(b.spent) }} / {{ fmt(b.budget) }}</span></div><div class="budget-bar"><div class="budget-fill" :class="{over:b.spent>b.budget}" :style="{width:Math.min(b.spent/b.budget*100,100)+'%'}"></div></div></div></div></div>
          </div>
        </div>

        <!-- Manage -->
        <div v-if="activeTab==='manage'" class="tab-content">
          <h2 class="content-title">⚙ 系统管理</h2>
          <div class="manage-tabs">
            <button v-for="t in [{id:'category',label:'分类管理'},{id:'account',label:'账户管理'},{id:'budget',label:'预算设置'},{id:'backup',label:'数据备份'},{id:'log',label:'运行日志'}]" :key="t.id" class="manage-tab" :class="{active:manageTab===t.id}" @click="manageTab=t.id;if(t.id==='log')fetchLogs();if(t.id==='backup')fetchBackups()">{{ t.label }}</button>
          </div>

          <div v-if="manageTab==='category'" class="manage-section">
            <div class="add-bar"><input v-model="newCatName" placeholder="名称" class="fi" /><select v-model="newCatType" class="fi"><option value="expense">支出</option><option value="income">收入</option></select><input v-model="newCatIcon" placeholder="📌" class="fi icon" /><input v-model="newCatColor" type="color" class="color-picker" /><button class="btn-add" @click="addCategory">添加</button></div>
            <div class="card-grid">
              <div v-for="cat in categories" :key="cat.id" class="mc">
                <div class="mc-icon" :style="{background:cat.color+'18'}">{{ cat.icon }}</div>
                <div class="mc-body"><div class="mc-name">{{ cat.name }}</div><span class="mc-type" :class="cat.type">{{ cat.type==='expense'?'支出':'收入' }}</span></div>
                <button class="btn-del" @click="deleteCategory(cat.id)">✕</button>
              </div>
            </div>
          </div>

          <div v-if="manageTab==='account'" class="manage-section">
            <div class="add-bar"><input v-model="newAccName" placeholder="账户名称" class="fi" /><select v-model="newAccType" class="fi"><option value="cash">现金</option><option value="bank">银行卡</option><option value="wechat">微信</option><option value="alipay">支付宝</option><option value="credit">信用卡</option></select><button class="btn-add" @click="addAccount">添加</button></div>
            <div class="card-grid">
              <div v-for="acc in accounts" :key="acc.id" class="mc" :class="{inactive:acc.status==='inactive'}">
                <div class="mc-icon">{{ {cash:'💵',bank:'🏦',wechat:'💬',alipay:'🔵',credit:'💳'}[acc.type]||'💳' }}</div>
                <div class="mc-body"><div class="mc-name">{{ acc.name }}</div><div class="mc-balance">{{ fmt(acc.balance) }}</div></div>
                <button class="btn-status" :class="acc.status" @click="toggleAccountStatus(acc.id,acc.status)" :title="acc.status==='active'?'停用':'启用'">{{ acc.status==='active'?'✓':'○' }}</button>
                <button class="btn-del" @click="deleteAccount(acc.id)">✕</button>
              </div>
            </div>
          </div>

          <div v-if="manageTab==='budget'" class="manage-section">
            <div class="budget-hint">为支出分类设置月度预算，在总览页查看进度</div>
            <div class="card-grid">
              <div v-for="cat in categories.filter(c=>c.type==='expense')" :key="cat.id" class="mc">
                <div class="mc-icon" :style="{background:cat.color+'18'}">{{ cat.icon }}</div>
                <div class="mc-body"><div class="mc-name">{{ cat.name }}</div><div class="mc-budget-row"><span class="mc-prefix">¥</span><input v-model.number="budgetEdit[cat.id]" type="number" placeholder="0" class="budget-input" @change="saveBudget(cat.id)" /></div></div>
                <button class="btn-save" @click="saveBudget(cat.id)">保存</button>
              </div>
            </div>
          </div>

          <!-- Backup -->
          <div v-if="manageTab==='backup'" class="manage-section">
            <div class="backup-toolbar"><button class="btn-add" @click="createBackup">📦 创建备份</button><span class="backup-hint">备份文件存储在服务器，包含完整数据</span></div>
            <div v-if="backups.length===0" class="chart-empty" style="height:100px">暂无备份</div>
            <div v-for="b in backups" :key="b.name" class="backup-item">
              <div class="backup-info"><span class="backup-name">{{ b.name }}</span><span class="backup-meta">{{ b.time }} · {{ (b.size/1024).toFixed(1) }} KB</span></div>
              <button class="btn-save" @click="restoreBackup(b.name)" style="color:#dc2626;border-color:#dc2626">恢复</button>
            </div>
          </div>

          <!-- Log Viewer -->
          <div v-if="manageTab==='log'" class="manage-section">
            <div class="log-toolbar">
              <select v-model="logLevel" @change="fetchLogs" class="fi"><option value="">全部级别</option><option value="INFO">INFO</option><option value="WARNING">WARNING</option><option value="ERROR">ERROR</option></select>
              <select v-model="logLines" @change="fetchLogs" class="fi"><option :value="50">50 条</option><option :value="100">100 条</option><option :value="200">200 条</option></select>
              <button class="btn-add" @click="fetchLogs">↻ 刷新</button>
              <button class="btn-add" @click="startAutoRefresh" v-if="!autoRefresh">▶ 自动</button>
              <button class="btn-add" @click="stopAutoRefresh" v-if="autoRefresh">■ 停止</button>
              <span style="flex:1"></span><span class="log-count">{{ logs.length }} 条</span>
              <button class="btn-del log-clear" @click="clearLogs">清空</button>
            </div>
            <div class="log-list">
              <div v-for="(log,i) in logs" :key="i" class="log-entry" :class="log.level">
                <span class="log-time">{{ log.time?.slice(11,23)||'' }}</span>
                <span class="log-badge" :class="log.level||'RAW'">{{ log.level||'RAW' }}</span>
                <span class="log-msg">{{ log.message }}</span>
                <span class="log-ctx" v-if="log.req?._compressed" :title="JSON.stringify(log.req)">📦 {{ log.req.original_size }}B→{{ log.req.compressed_size }}B</span>
                <span class="log-ctx" v-if="log.ctx?._compressed" :title="JSON.stringify(log.ctx)">📦 {{ log.ctx.original_size }}B→{{ log.ctx.compressed_size }}B</span>
                <span class="log-error" v-if="log.error" :title="log.error">⚠️</span>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>

    <Transition name="t"><div v-if="showToast" class="toast" :class="toastType">{{ toastMessage }}</div></Transition>
  </div>
</template>

<style scoped>
.app-layout { display: flex; min-height: 100vh; background: var(--bg-primary); }

/* === Sidebar === */
.sidebar { width: var(--sidebar-width); min-width: var(--sidebar-width); background: var(--bg-sidebar); border-right: 1px solid var(--border); display: flex; flex-direction: column; position: sticky; top: 0; height: 100vh; overflow: hidden; z-index: 100; transition: width .25s; }
.sidebar.collapsed { width: 60px; min-width: 60px; }
.sidebar-header { display: flex; align-items: center; justify-content: space-between; padding: 20px 16px; border-bottom: 1px solid var(--border); }
.logo { display: flex; align-items: center; gap: 10px; }
.logo-icon { font-size: 22px; color: var(--primary); }
.logo-text { font-size: 18px; font-weight: 700; color: var(--text-title); letter-spacing: .5px; }
.collapse-btn { background: none; border: 1px solid var(--border); color: var(--text-muted); width: 26px; height: 26px; border-radius: 6px; cursor: pointer; display: flex; align-items: center; justify-content: center; font-size: 10px; transition: all .2s; }
.collapse-btn:hover { background: var(--bg-card-hover); color: var(--text-body); }
.nav-list { flex: 1; display: flex; flex-direction: column; padding: 12px 8px; gap: 2px; }
.nav-item { display: flex; align-items: center; gap: 12px; padding: 10px 12px; background: transparent; border: none; border-radius: var(--radius-sm); color: var(--text-body); cursor: pointer; font-size: 14px; position: relative; transition: all .15s; text-align: left; width: 100%; }
.nav-item:hover { background: var(--bg-card-hover); color: var(--text-title); }
.nav-item.active { background: var(--primary-bg); color: var(--primary); font-weight: 600; }
.nav-icon { font-size: 15px; width: 20px; text-align: center; flex-shrink: 0; }
.nav-indicator { position: absolute; right: 8px; width: 4px; height: 4px; border-radius: 50%; background: var(--primary); }
.sidebar-footer { padding: 16px; border-top: 1px solid var(--border); }
.footer-date { font-size: 11px; color: var(--text-muted); }

/* === Main === */
.main-area { flex: 1; padding: 24px; overflow-y: auto; max-height: 100vh; }

/* === Stats Cards === */
.stats-row { display: grid; grid-template-columns: repeat(4,1fr); gap: 16px; margin-bottom: 24px; }
.stat-card { display: flex; align-items: flex-start; gap: 14px; padding: 20px 24px; border-radius: var(--radius); background: var(--bg-card); box-shadow: 0 2px 12px rgba(0,0,0,0.06); border: 1px solid var(--border); transition: transform .2s, box-shadow .2s; cursor: default; }
.stat-card:hover { box-shadow: 0 4px 20px rgba(0,0,0,0.1); transform: translateY(-2px); }
.stat-card.income-card { background: #f0fdf4; border-color: rgba(22,163,74,0.15); }
.stat-card.expense-card { background: #fef2f2; border-color: rgba(220,38,38,0.15); }
.stat-icon-wrap { width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 18px; font-weight: 700; flex-shrink: 0; }
.stat-icon-wrap.income { background: rgba(22,163,74,0.12); color: #16a34a; }
.stat-icon-wrap.expense { background: rgba(220,38,38,0.12); color: #dc2626; }
.stat-icon-wrap.net { background: var(--primary-bg); color: var(--primary); }
.stat-icon-wrap.assets { background: rgba(0,0,0,0.04); color: var(--text-muted); }
.stat-body { flex: 1; }
.stat-label { font-size: 12px; color: var(--text-muted); margin-bottom: 2px; }
.stat-value { font-size: 22px; font-weight: 800; line-height: 1.3; letter-spacing: -.3px; }
.stat-value.income { color: #16a34a; }
.stat-value.expense { color: #dc2626; }
.stat-value.net { color: var(--text-title); }
.stat-value.assets { color: var(--text-title); }
.stat-change { font-size: 11px; margin-top: 6px; font-weight: 600; }
.stat-change.up { color: #22c55e; }
.stat-change.down { color: #ef4444; }
.change-arrow { font-weight: 700; }
.stat-sub { font-size: 12px; color: #86909c; margin-top: 6px; }

/* === Charts === */
.charts-row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 24px; }
.chart-card, .content-area { border-radius: var(--radius); background: var(--bg-card); box-shadow: 0 2px 12px rgba(0,0,0,0.06); border: 1px solid var(--border); }
.chart-card { padding: 20px 24px; display: flex; flex-direction: column; }
.chart-card.wide { grid-column: 1 / -1; }
.chart-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.chart-header h3 { font-size: 15px; font-weight: 600; color: var(--text-title); margin: 0; }
.chart-badge { font-size: 11px; color: #86909c; padding: 2px 10px; border-radius: 10px; background: var(--bg-card-hover); border: 1px solid var(--border); }
.chart-body { flex: 1; height: 210px; position: relative; }
.chart-body.doughnut-wrap { display: flex; align-items: center; justify-content: center; }
.chart-empty { display: flex; align-items: center; justify-content: center; height: 100%; color: #86909c; font-size: 13px; }

/* === Budget === */
.budget-section { padding: 12px 0 0; border-top: 1px solid var(--border); margin-top: 12px; }
.budget-item { margin-bottom: 8px; }
.budget-head { display: flex; justify-content: space-between; font-size: 12px; color: var(--text-body); margin-bottom: 4px; }
.budget-nums { color: #86909c; font-size: 11px; }
.budget-bar { height: 6px; background: #f0f0f0; border-radius: 3px; overflow: hidden; }
.budget-fill { height: 100%; border-radius: 3px; background: var(--primary); transition: width .3s; }
.budget-fill.over { background: #dc2626; }

/* === Content === */
.content-area { padding: 24px; }
.content-title { font-size: 18px; font-weight: 600; color: var(--text-title); margin: 0 0 20px; display: flex; align-items: center; gap: 8px; }

/* === Record Form === */
.type-selector { display: flex; gap: 6px; margin-bottom: 20px; background: #f0f0f0; padding: 4px; border-radius: var(--radius-sm); width: fit-content; }
.type-btn { padding: 8px 20px; border: none; border-radius: 6px; background: transparent; color: var(--text-body); cursor: pointer; font-size: 13px; font-weight: 500; transition: all .15s; }
.type-btn:hover { color: var(--text-title); }
.type-btn.active { background: var(--bg-card); color: var(--primary); box-shadow: 0 1px 4px rgba(0,0,0,0.08); font-weight: 600; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.form-group { display: flex; flex-direction: column; gap: 6px; }
.form-group.full-width { grid-column: 1 / -1; }
.form-label { font-size: 12px; font-weight: 600; color: var(--text-body); }
.required { color: #dc2626; }
.input-wrap { position: relative; }
.input-prefix { position: absolute; left: 12px; top: 50%; transform: translateY(-50%); color: #86909c; font-size: 14px; z-index: 1; pointer-events: none; }
.form-input { width: 100%; padding: 9px 12px; background: #f7f8fa; border: 1px solid #e5e6eb; border-radius: var(--radius-sm); color: var(--text-body); font-size: 14px; transition: border-color .2s, box-shadow .2s; box-sizing: border-box; appearance: none; }
.form-input.with-prefix { padding-left: 32px; }
.form-input:focus { border-color: var(--primary); box-shadow: 0 0 0 2px var(--primary-bg); }
.form-input:hover { border-color: #c9cdd4; }
.form-input.error { border-color: #dc2626; }
.form-input::placeholder { color: #b3b8c0; }
select.form-input { cursor: pointer; background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10' viewBox='0 0 10 10'%3E%3Cpath fill='%2386909c' d='M5 7L1 3h8z'/%3E%3C/svg%3E"); background-repeat: no-repeat; background-position: right 10px center; padding-right: 32px; }
.field-error { font-size: 11px; color: #dc2626; margin-top: 2px; }

.quick-amounts { display: flex; gap: 6px; margin-top: 6px; }
.quick-btn { padding: 4px 14px; border: 1px solid #e5e6eb; border-radius: 6px; background: #f7f8fa; color: #86909c; cursor: pointer; font-size: 12px; transition: all .15s; }
.quick-btn:hover { border-color: var(--primary); color: var(--primary); background: var(--primary-bg); }
.quick-btn.active { border-color: var(--primary); color: #fff; background: var(--primary); }

/* === Button === */
.btn-primary { width: 100%; margin-top: 20px; padding: 11px; background: var(--primary); border: none; border-radius: var(--radius-sm); color: #fff; font-size: 15px; font-weight: 600; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 8px; transition: all .2s; }
.btn-primary:hover { background: #3b7bff; transform: translateY(-1px); box-shadow: 0 4px 16px rgba(22,93,255,0.3); }
.btn-primary:active { transform: translateY(0); }
.btn-primary:disabled { opacity: .6; cursor: not-allowed; transform: none; box-shadow: none; }
.btn-primary.loading { opacity: .8; }
.spinner { width: 16px; height: 16px; border: 2px solid rgba(255,255,255,.3); border-top-color: #fff; border-radius: 50%; animation: spin .6s linear infinite; }
@keyframes spin { to { transform: rotate(360deg) } }

.btn-add { padding: 7px 16px; background: var(--primary); border: none; border-radius: var(--radius-sm); color: #fff; font-size: 13px; font-weight: 600; cursor: pointer; transition: all .15s; white-space: nowrap; }
.btn-add:hover { background: #3b7bff; }
.btn-del { background: rgba(220,38,38,0.08); border: none; color: #dc2626; width: 28px; height: 28px; border-radius: 6px; cursor: pointer; display: flex; align-items: center; justify-content: center; font-size: 12px; transition: all .15s; opacity: 0; flex-shrink: 0; }
.mc:hover .btn-del { opacity: 1; }
.btn-del:hover { background: rgba(220,38,38,0.2); }
.btn-status { width: 28px; height: 28px; border-radius: 6px; border: none; cursor: pointer; font-size: 12px; transition: all .15s; flex-shrink: 0; }
.btn-status.active { background: rgba(22,163,74,0.12); color: #16a34a; }
.btn-status.inactive { background: #f0f0f0; color: #86909c; }
.btn-save { padding: 6px 14px; border: 1px solid #e5e6eb; border-radius: 6px; background: #f7f8fa; color: var(--text-body); cursor: pointer; font-size: 12px; transition: all .15s; }
.btn-save:hover { border-color: var(--primary); color: var(--primary); }
.btn-text { padding: 6px 14px; border: 1px solid var(--border); border-radius: var(--radius-sm); background: var(--bg-card-hover); color: var(--text-body); cursor: pointer; font-size: 12px; transition: all .15s; white-space: nowrap; }
.btn-text:hover { border-color: var(--primary); color: var(--primary); }

/* === Bill List === */
.list-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; flex-wrap: wrap; gap: 8px; }
.list-actions { display: flex; align-items: center; gap: 10px; }
.filter-summary { display: flex; align-items: center; gap: 8px; font-size: 12px; color: #86909c; }
.filter-summary strong { font-weight: 700; }
.filter-summary strong.income { color: #16a34a; }
.filter-summary strong.expense { color: #dc2626; }
.divider { color: var(--border); }
.count-badge { font-size: 11px; padding: 2px 8px; background: #f0f0f0; border-radius: 10px; }

.filter-bar { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; align-items: center; }
.filter-select { padding: 6px 28px 6px 10px; background: #f7f8fa; border: 1px solid #e5e6eb; border-radius: var(--radius-sm); color: var(--text-body); font-size: 12px; cursor: pointer; appearance: none; background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10' viewBox='0 0 10 10'%3E%3Cpath fill='%2386909c' d='M5 7L1 3h8z'/%3E%3C/svg%3E"); background-repeat: no-repeat; background-position: right 8px center; transition: border-color .15s; }
.filter-select:focus { border-color: var(--primary); }

.bill-item { display: flex; align-items: center; gap: 12px; padding: 12px 0; border-bottom: 1px solid var(--border); transition: background .15s; }
.bill-item:first-child { padding-top: 0; }
.bill-item:last-child { border-bottom: none; padding-bottom: 0; }
.bill-item:hover { background: #f8f9fb; margin: 0 -24px; padding: 12px 24px; border-radius: 0; }
.bill-left { display: flex; align-items: center; gap: 12px; flex: 1; min-width: 0; }
.bill-icon-wrap { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 15px; font-weight: 700; flex-shrink: 0; }
.bill-icon-wrap.expense { background: rgba(220,38,38,0.1); color: #dc2626; }
.bill-icon-wrap.income { background: rgba(22,163,74,0.1); color: #16a34a; }
.bill-icon-wrap.transfer { background: var(--primary-bg); color: var(--primary); }
.bill-info { display: flex; flex-direction: column; gap: 2px; }
.bill-category { font-size: 14px; font-weight: 600; color: var(--text-title); }
.bill-meta { font-size: 12px; color: #86909c; }
.bill-note-col { flex: 0 1 auto; min-width: 0; max-width: 160px; }
.bill-note { font-size: 12px; color: #86909c; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bill-amount { font-size: 15px; font-weight: 700; white-space: nowrap; flex-shrink: 0; }
.bill-amount.expense { color: #dc2626; }
.bill-amount.income { color: #16a34a; }
.empty-state { text-align: center; padding: 48px 0; }
.empty-icon { font-size: 32px; margin-bottom: 8px; opacity: .2; }
.empty-text { color: #86909c; font-size: 14px; }

/* === Stats Tab === */
.stats-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.stats-card { border-radius: var(--radius); background: var(--bg-card); border: 1px solid var(--border); padding: 20px 24px; }
.stats-card h3 { font-size: 14px; font-weight: 600; color: var(--text-title); margin: 0 0 14px; }
.budget-list { padding: 4px 0; }
.budget-row { margin-bottom: 12px; }
.budget-row:last-child { margin-bottom: 0; }

/* === Manage === */
.manage-tabs { display: flex; gap: 4px; margin-bottom: 18px; background: #f0f0f0; padding: 4px; border-radius: var(--radius-sm); width: fit-content; flex-wrap: wrap; }
.manage-tab { padding: 7px 18px; border: none; border-radius: 6px; background: transparent; color: var(--text-body); cursor: pointer; font-size: 13px; font-weight: 500; transition: all .15s; }
.manage-tab.active { background: var(--bg-card); color: var(--text-title); box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
.manage-section { animation: fadeIn .2s ease; }
.add-bar { display: flex; gap: 8px; align-items: center; margin-bottom: 16px; flex-wrap: wrap; }
.add-bar .fi { padding: 7px 10px; background: #f7f8fa; border: 1px solid #e5e6eb; border-radius: var(--radius-sm); color: var(--text-body); font-size: 13px; transition: border-color .15s; }
.add-bar .fi:focus { border-color: var(--primary); }
.add-bar .fi.icon { width: 48px; text-align: center; }
.color-picker { width: 36px; height: 36px; padding: 2px; border: 1px solid #e5e6eb; border-radius: var(--radius-sm); background: var(--bg-card); cursor: pointer; }
.card-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 10px; }
.mc { display: flex; align-items: center; gap: 12px; padding: 14px 16px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: #f7f8fa; transition: all .15s; }
.mc:hover { background: var(--bg-card); border-color: var(--border); box-shadow: 0 1px 4px rgba(0,0,0,0.04); }
.mc.inactive { opacity: .5; }
.mc-icon { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 18px; flex-shrink: 0; }
.mc-body { flex: 1; min-width: 0; }
.mc-name { font-size: 14px; font-weight: 600; color: var(--text-title); }
.mc-type { font-size: 11px; padding: 1px 8px; border-radius: 8px; display: inline-block; margin-top: 3px; font-weight: 500; }
.mc-type.expense { background: rgba(220,38,38,0.08); color: #dc2626; }
.mc-type.income { background: rgba(22,163,74,0.08); color: #16a34a; }
.mc-balance { font-size: 13px; color: #86909c; font-weight: 600; margin-top: 2px; }
.mc-prefix { color: #86909c; margin-right: 2px; }
.budget-input { width: 100px; padding: 4px 8px; border: 1px solid #e5e6eb; border-radius: 6px; background: var(--bg-card); color: var(--text-body); font-size: 13px; }
.budget-input:focus { border-color: var(--primary); }
.budget-hint { font-size: 12px; color: #86909c; margin-bottom: 16px; }

/* === Backup === */
.backup-toolbar { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.backup-hint { font-size: 12px; color: #86909c; }
.backup-item { display: flex; align-items: center; justify-content: space-between; padding: 12px 16px; border: 1px solid var(--border); border-radius: var(--radius-sm); margin-bottom: 8px; transition: background .15s; }
.backup-item:hover { background: #f8f9fb; }
.backup-info { display: flex; flex-direction: column; gap: 2px; }
.backup-name { font-size: 13px; font-weight: 600; color: var(--text-title); }
.backup-meta { font-size: 11px; color: #86909c; }

/* === Log Viewer === */
.log-toolbar { display: flex; gap: 8px; align-items: center; margin-bottom: 12px; flex-wrap: wrap; }
.log-toolbar .fi { padding: 6px 10px; background: #f7f8fa; border: 1px solid #e5e6eb; border-radius: var(--radius-sm); color: var(--text-body); font-size: 12px; }
.log-toolbar .fi:focus { border-color: var(--primary); }
.log-count { font-size: 12px; color: #86909c; padding: 4px 10px; background: #f0f0f0; border-radius: 10px; }
.log-clear { opacity: 1 !important; padding: 0 10px; width: auto !important; height: 30px !important; font-size: 12px; border-radius: var(--radius-sm) !important; }
.log-list { max-height: 420px; overflow-y: auto; font-family: 'SF Mono', 'Cascadia Code', Consolas, monospace; font-size: 11px; line-height: 1.6; background: #f7f8fa; border: 1px solid #e5e6eb; border-radius: var(--radius-sm); padding: 4px 0; }
.log-entry { display: flex; align-items: center; gap: 8px; padding: 4px 12px; border-bottom: 1px solid rgba(0,0,0,0.03); transition: background .1s; min-height: 26px; }
.log-entry:last-child { border-bottom: none; }
.log-entry:hover { background: rgba(0,0,0,0.02); }
.log-entry.ERROR { background: rgba(220,38,38,0.04); }
.log-entry.WARNING { background: rgba(255,170,0,0.04); }
.log-time { color: #86909c; flex-shrink: 0; width: 80px; }
.log-badge { font-size: 9px; padding: 1px 6px; border-radius: 4px; font-weight: 700; flex-shrink: 0; width: 52px; text-align: center; }
.log-badge.INFO { background: var(--primary-bg); color: var(--primary); }
.log-badge.WARNING { background: rgba(255,170,0,0.12); color: #c87619; }
.log-badge.ERROR { background: rgba(220,38,38,0.12); color: #dc2626; }
.log-badge.RAW { background: rgba(0,0,0,0.04); color: #86909c; }
.log-msg { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text-body); }
.log-ctx { font-size: 10px; cursor: help; color: #86909c; flex-shrink: 0; }
.log-error { cursor: help; flex-shrink: 0; }

/* === Toast === */
.toast { position: fixed; bottom: 32px; left: 50%; transform: translateX(-50%); border: 1px solid var(--border); color: var(--text-title); padding: 12px 28px; border-radius: var(--radius-sm); font-size: 14px; font-weight: 500; z-index: 1000; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }
.toast.success { background: #f0fdf4; border-color: rgba(22,163,74,0.2); }
.toast.error { background: #fef2f2; border-color: rgba(220,38,38,0.2); }
.t-enter-active { transition: all .25s ease; }
.t-leave-active { transition: all .2s ease; }
.t-enter-from { opacity: 0; transform: translateX(-50%) translateY(16px); }
.t-leave-to { opacity: 0; transform: translateX(-50%) translateY(8px); }

@keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }
.tab-content { animation: fadeIn .25s ease; }

/* === Responsive === */
@media (max-width: 768px) {
  .sidebar { width: 60px; min-width: 60px; }
  .sidebar .logo-text, .sidebar .nav-label, .sidebar .nav-indicator, .sidebar .sidebar-footer { display: none; }
  .sidebar .collapse-btn { display: none; }
  .sidebar .sidebar-header { justify-content: center; padding: 16px 8px; }
  .sidebar .nav-item { justify-content: center; padding: 10px 8px; }
  .main-area { padding: 16px; }
  .stats-row { grid-template-columns: repeat(2,1fr); }
  .charts-row { grid-template-columns: 1fr; }
  .chart-card.wide { grid-column: 1; }
  .form-grid { grid-template-columns: 1fr; }
  .stats-grid { grid-template-columns: 1fr; }
  .list-header { flex-direction: column; align-items: flex-start; }
}
</style>

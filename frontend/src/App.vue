<script setup>
import { ref, computed, onMounted } from 'vue'
import { Bar, Doughnut } from 'vue-chartjs'
import {
  Chart as ChartJS,
  CategoryScale, LinearScale, BarElement, ArcElement,
  PointElement, LineElement, Title, Tooltip, Legend, Filler
} from 'chart.js'

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, PointElement, LineElement, Title, Tooltip, Legend, Filler)
ChartJS.defaults.color = '#86909c'
ChartJS.defaults.borderColor = 'rgba(255,255,255,0.06)'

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

const records = ref([])
const categories = ref([])
const accounts = ref([])
const members = ref([])
const stats = ref({})
const newCatName = ref('')
const newCatType = ref('expense')
const newCatIcon = ref('📌')
const newCatColor = ref('#165dff')
const newAccName = ref('')
const newAccType = ref('cash')
const showToast = ref(false)
const toastMessage = ref('')
const toastType = ref('success')
const sidebarCollapsed = ref(false)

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

const quickAmounts = [100, 200, 500, 1000, 2000]

const fetchData = async () => {
  try {
    const [catRes, accRes, memRes, recRes, statsRes] = await Promise.all([
      fetch(`${API}/categories`),
      fetch(`${API}/accounts`),
      fetch(`${API}/members`),
      fetch(`${API}/transactions`),
      fetch(`${API}/stats`)
    ])
    categories.value = await catRes.json()
    accounts.value = await accRes.json()
    members.value = await memRes.json()
    records.value = await recRes.json()
    stats.value = await statsRes.json()
  } catch (e) {
    console.error('fetch error', e)
  }
}

const fetchFilteredRecords = async () => {
  const params = new URLSearchParams()
  if (filterType.value) params.set('type', filterType.value)
  if (filterAccount.value) params.set('account_id', filterAccount.value)
  if (filterCategory.value) params.set('category_id', filterCategory.value)

  const now = new Date()
  if (filterPeriod.value === 'this_month') {
    params.set('start_date', `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-01`)
  } else if (filterPeriod.value === 'last_30') {
    const d = new Date(now); d.setDate(d.getDate() - 30)
    params.set('start_date', d.toISOString().split('T')[0])
  }

  try {
    const res = await fetch(`${API}/transactions?${params.toString()}`)
    records.value = await res.json()
  } catch (e) {
    console.error('filter error', e)
  }
}

const filteredSummaries = computed(() => {
  let income = 0, expense = 0
  records.value.forEach(r => {
    if (r.type === 'income') income += r.amount
    else if (r.type === 'expense') expense += r.amount
  })
  return { income, expense, net: income - expense }
})

const expenseByCategory = computed(() => {
  const map = {}
  records.value.filter(r => r.type === 'expense').forEach(r => {
    const cat = categories.value.find(c => c.id === r.category_id)
    const name = cat ? `${cat.icon || ''} ${cat.name}` : '未分类'
    map[name] = (map[name] || 0) + r.amount
  })
  let entries = Object.entries(map).sort((a, b) => b[1] - a[1])
  if (entries.length > 5) {
    const top5 = entries.slice(0, 5)
    const otherSum = entries.slice(5).reduce((s, e) => s + e[1], 0)
    if (otherSum > 0) top5.push(['其他', otherSum])
    entries = top5
  }
  return entries
})

const barChartData = computed(() => ({
  labels: expenseByCategory.value.map(e => e[0]),
  datasets: [{
    label: '支出',
    data: expenseByCategory.value.map(e => e[1]),
    backgroundColor: ['rgba(22,93,255,0.75)', 'rgba(0,180,42,0.75)', 'rgba(245,63,63,0.75)', 'rgba(134,144,156,0.75)', 'rgba(22,93,255,0.45)', 'rgba(134,144,156,0.35)'],
    borderRadius: 4,
    borderSkipped: false
  }]
}))

const barChartOptions = {
  responsive: true, maintainAspectRatio: false, indexAxis: 'y',
  plugins: {
    legend: { display: false },
    tooltip: {
      backgroundColor: 'rgba(22,22,35,0.95)', titleColor: '#f1f5f9', bodyColor: '#c0c5cc',
      borderColor: 'rgba(255,255,255,0.08)', borderWidth: 1,
      callbacks: { label: ctx => ` ¥${ctx.raw.toFixed(2)}` }
    }
  },
  scales: {
    x: { grid: { color: 'rgba(255,255,255,0.03)' }, ticks: { color: '#6b7280', callback: v => '¥' + v.toFixed(0) } },
    y: { grid: { display: false }, ticks: { color: '#c0c5cc', font: { size: 12 } } }
  }
}

const doughnutData = computed(() => ({
  labels: ['收入', '支出'],
  datasets: [{
    data: [stats.value.this_month_income || 0, stats.value.this_month_expense || 0],
    backgroundColor: ['rgba(0,180,42,0.8)', 'rgba(245,63,63,0.8)'],
    borderColor: ['rgba(0,180,42,0.3)', 'rgba(245,63,63,0.3)'],
    borderWidth: 2, hoverOffset: 8
  }]
}))

const doughnutOptions = {
  responsive: true, maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'bottom', labels: { color: '#c0c5cc', padding: 16, usePointStyle: true, font: { size: 12 } }
    },
    tooltip: {
      backgroundColor: 'rgba(22,22,35,0.95)', titleColor: '#f1f5f9', bodyColor: '#c0c5cc',
      borderColor: 'rgba(255,255,255,0.08)', borderWidth: 1,
      callbacks: { label: ctx => ` ${ctx.label}: ¥${ctx.raw.toFixed(2)}` }
    }
  },
  cutout: '68%'
}

const trendChartData = computed(() => {
  const trend = stats.value.trend || []
  const daily = {}
  trend.forEach(t => {
    if (!daily[t.date]) daily[t.date] = { income: 0, expense: 0 }
    daily[t.date][t.type] = (daily[t.date][t.type] || 0) + t.total
  })
  const sorted = Object.entries(daily).sort((a, b) => a[0].localeCompare(b[0]))
  const labels = sorted.map(e => e[0].slice(5))
  const incomeData = sorted.map(e => e[1].income || 0)
  const expenseData = sorted.map(e => e[1].expense || 0)

  return {
    labels,
    datasets: [
      {
        label: '收入',
        data: incomeData,
        borderColor: '#00b42a',
        backgroundColor: 'rgba(0,180,42,0.06)',
        fill: true, tension: 0.4, pointRadius: 2,
        pointBackgroundColor: '#00b42a',
        pointBorderColor: '#161623', pointBorderWidth: 2,
        borderWidth: 2
      },
      {
        label: '支出',
        data: expenseData,
        borderColor: '#f53f3f',
        backgroundColor: 'rgba(245,63,63,0.06)',
        fill: true, tension: 0.4, pointRadius: 2,
        pointBackgroundColor: '#f53f3f',
        pointBorderColor: '#161623', pointBorderWidth: 2,
        borderWidth: 2
      }
    ]
  }
})

const trendChartOptions = {
  responsive: true, maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'top', align: 'end', labels: { color: '#c0c5cc', usePointStyle: true, padding: 12, font: { size: 11 } }
    },
    tooltip: {
      backgroundColor: 'rgba(22,22,35,0.95)', titleColor: '#f1f5f9', bodyColor: '#c0c5cc',
      borderColor: 'rgba(255,255,255,0.08)', borderWidth: 1,
      callbacks: { label: ctx => ` ${ctx.dataset.label}: ¥${ctx.raw.toFixed(2)}` }
    }
  },
  scales: {
    x: { grid: { display: false }, ticks: { color: '#6b7280', font: { size: 10 }, maxTicksLimit: 10 } },
    y: {
      grid: { color: 'rgba(255,255,255,0.03)' },
      ticks: { color: '#6b7280', callback: v => '¥' + v }
    }
  }
}

const filteredCategories = computed(() => {
  if (recordType.value === 'transfer') return []
  return categories.value.filter(c => c.type === recordType.value)
})

const submitRecord = async () => {
  if (!amount.value || !selectedCategory.value || !selectedAccount.value) {
    toast('请填写完整信息', 'error')
    return
  }
  try {
    const res = await fetch(`${API}/transactions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        type: recordType.value,
        amount: parseFloat(amount.value),
        date: selectedDate.value,
        category_id: selectedCategory.value,
        account_id: selectedAccount.value,
        to_account_id: recordType.value === 'transfer' ? toAccount.value : null,
        member_id: selectedMember.value || 1,
        note: note.value
      })
    })
    if (res.ok) {
      amount.value = ''; note.value = ''; selectedCategory.value = ''; toAccount.value = ''
      toast('记账成功！', 'success')
      fetchData()
    }
  } catch (e) {
    toast('记账失败：' + e.message, 'error')
  }
}

const addCategory = async () => {
  if (!newCatName.value) return
  try {
    await fetch(`${API}/categories`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: newCatName.value, type: newCatType.value, icon: newCatIcon.value, color: newCatColor.value })
    })
    newCatName.value = ''
    toast('分类添加成功', 'success')
    fetchData()
  } catch (e) { toast('添加失败：' + e.message, 'error') }
}

const deleteCategory = async (id) => {
  if (!confirm('确定删除此分类吗？')) return
  try {
    await fetch(`${API}/categories?id=${id}`, { method: 'DELETE' })
    toast('分类已删除', 'success')
    fetchData()
  } catch (e) { toast('删除失败：' + e.message, 'error') }
}

const addAccount = async () => {
  if (!newAccName.value) return
  try {
    await fetch(`${API}/accounts`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: newAccName.value, type: newAccType.value, balance: 0 })
    })
    newAccName.value = ''
    toast('账户添加成功', 'success')
    fetchData()
  } catch (e) { toast('添加失败：' + e.message, 'error') }
}

const deleteAccount = async (id) => {
  if (!confirm('确定删除此账户吗？')) return
  try {
    await fetch(`${API}/accounts?id=${id}`, { method: 'DELETE' })
    toast('账户已删除', 'success')
    fetchData()
  } catch (e) { toast('删除失败：' + e.message, 'error') }
}

const toast = (msg, type = 'success') => {
  toastMessage.value = msg
  toastType.value = type
  showToast.value = true
  setTimeout(() => { showToast.value = false }, 2500)
}

const getCategoryInfo = (id) => categories.value.find(c => c.id === id) || {}
const getAccountName = (id) => { const a = accounts.value.find(a => a.id === id); return a ? a.name : '' }
const getMemberName = (id) => { const m = members.value.find(m => m.id === id); return m ? m.name : '' }
const fmt = v => '¥' + (v || 0).toFixed(2)

const onQuickAmount = (val) => { amount.value = String(val) }

onMounted(() => { fetchData() })
</script>

<template>
  <div class="app-layout">
    <!-- Sidebar -->
    <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="sidebar-header">
        <div class="logo">
          <span class="logo-icon">◈</span>
          <span class="logo-text" v-show="!sidebarCollapsed">家庭财务</span>
        </div>
        <button class="collapse-btn" @click="sidebarCollapsed = !sidebarCollapsed">
          <span v-show="!sidebarCollapsed">◀</span>
          <span v-show="sidebarCollapsed">▶</span>
        </button>
      </div>
      <nav class="nav-list">
        <button v-for="item in navItems" :key="item.id" class="nav-item" :class="{ active: activeTab === item.id }" @click="activeTab = item.id">
          <span class="nav-icon">{{ item.icon }}</span>
          <span class="nav-label" v-show="!sidebarCollapsed">{{ item.label }}</span>
          <span v-if="activeTab === item.id && !sidebarCollapsed" class="nav-indicator"></span>
        </button>
      </nav>
      <div class="sidebar-footer" v-show="!sidebarCollapsed">
        <div class="footer-date">{{ new Date().toLocaleDateString('zh-CN', { year: 'numeric', month: 'long', day: 'numeric' }) }}</div>
        <div class="footer-version">v1.0</div>
      </div>
    </aside>

    <!-- Main -->
    <main class="main-area">
      <!-- Stats Cards -->
      <section class="stats-row">
        <div class="stat-card glass">
          <div class="stat-icon-wrap income">↑</div>
          <div class="stat-body">
            <div class="stat-label">本月收入</div>
            <div class="stat-value income">{{ fmt(stats.this_month_income) }}</div>
            <div class="stat-change" :class="stats.income_change >= 0 ? 'up' : 'down'">
              {{ stats.income_change >= 0 ? '↑' : '↓' }} {{ Math.abs(stats.income_change).toFixed(1) }}%  vs 上月
            </div>
          </div>
        </div>
        <div class="stat-card glass">
          <div class="stat-icon-wrap expense">↓</div>
          <div class="stat-body">
            <div class="stat-label">本月支出</div>
            <div class="stat-value expense">{{ fmt(stats.this_month_expense) }}</div>
            <div class="stat-change" :class="stats.expense_change > 0 ? 'up' : 'down'">
              {{ stats.expense_change > 0 ? '↑' : '↓' }} {{ Math.abs(stats.expense_change).toFixed(1) }}%  vs 上月
            </div>
          </div>
        </div>
        <div class="stat-card glass">
          <div class="stat-icon-wrap net">◆</div>
          <div class="stat-body">
            <div class="stat-label">净收入</div>
            <div class="stat-value net">{{ fmt(stats.net_income) }}</div>
            <div class="stat-sub">累计结余</div>
          </div>
        </div>
        <div class="stat-card glass">
          <div class="stat-icon-wrap assets">●</div>
          <div class="stat-body">
            <div class="stat-label">总资产</div>
            <div class="stat-value assets">{{ fmt(stats.total_assets) }}</div>
            <div class="stat-sub">全部账户合计</div>
          </div>
        </div>
      </section>

      <!-- Dashboard -->
      <template v-if="activeTab === 'dashboard'">
        <section class="charts-row">
          <div class="chart-card glass">
            <div class="chart-header"><h3>支出分类 TOP5</h3></div>
            <div class="chart-body"><div v-if="expenseByCategory.length === 0" class="chart-empty">暂无支出数据</div><Bar v-else :data="barChartData" :options="barChartOptions" /></div>
          </div>
          <div class="chart-card glass">
            <div class="chart-header"><h3>本月收支</h3></div>
            <div class="chart-body doughnut-wrap"><div v-if="!stats.this_month_income && !stats.this_month_expense" class="chart-empty">暂无数据</div><Doughnut v-else :data="doughnutData" :options="doughnutOptions" /></div>
          </div>
          <div class="chart-card glass wide">
            <div class="chart-header"><h3>近30天收支趋势</h3></div>
            <div class="chart-body"><div v-if="!stats.trend || stats.trend.length === 0" class="chart-empty">暂无趋势数据</div><div v-else style="height: 100%"><canvas ref="trendCanvas" style="display:none"></canvas><div style="height: 100%"><Bar v-if="(stats.trend||[]).length>0" :data="trendChartData" :options="trendChartOptions" /></div></div></div>
          </div>
        </section>
      </template>

      <!-- Tab Content -->
      <section class="content-area glass">
        <!-- Record -->
        <div v-if="activeTab === 'record'" class="tab-content">
          <h2 class="content-title">✎ 记一笔</h2>
          <div class="type-selector">
            <button v-for="t in [{id:'expense',label:'支出',icon:'↓'},{id:'income',label:'收入',icon:'↑'},{id:'transfer',label:'转账',icon:'↔'}]" :key="t.id" class="type-btn" :class="{ active: recordType === t.id }" @click="recordType = t.id">
              <span class="type-icon">{{ t.icon }}</span><span>{{ t.label }}</span>
            </button>
          </div>
          <div class="form-grid">
            <div class="form-group">
              <label class="form-label">金额</label>
              <div class="input-wrap"><span class="input-prefix">¥</span><input v-model="amount" type="number" step="0.01" placeholder="0.00" class="form-input with-prefix" /></div>
              <div class="quick-amounts">
                <button v-for="v in quickAmounts" :key="v" class="quick-btn" @click="onQuickAmount(v)">¥{{ v }}</button>
              </div>
            </div>
            <div class="form-group">
              <label class="form-label">日期</label>
              <input v-model="selectedDate" type="date" class="form-input" />
            </div>
            <div v-if="recordType !== 'transfer'" class="form-group">
              <label class="form-label">分类</label>
              <select v-model="selectedCategory" class="form-input"><option value="" disabled>选择分类</option><option v-for="cat in filteredCategories" :key="cat.id" :value="cat.id">{{ cat.icon }} {{ cat.name }}</option></select>
            </div>
            <div class="form-group">
              <label class="form-label">{{ recordType === 'transfer' ? '转出账户' : '账户' }}</label>
              <select v-model="selectedAccount" class="form-input"><option value="" disabled>选择账户</option><option v-for="acc in accounts" :key="acc.id" :value="acc.id">{{ acc.name }} ({{ fmt(acc.balance) }})</option></select>
            </div>
            <div v-if="recordType === 'transfer'" class="form-group">
              <label class="form-label">转入账户</label>
              <select v-model="toAccount" class="form-input"><option value="" disabled>选择账户</option><option v-for="acc in accounts.filter(a => a.id != selectedAccount)" :key="acc.id" :value="acc.id">{{ acc.name }}</option></select>
            </div>
            <div v-if="recordType !== 'transfer'" class="form-group">
              <label class="form-label">成员</label>
              <select v-model="selectedMember" class="form-input"><option value="">选择成员</option><option v-for="mem in members" :key="mem.id" :value="mem.id">{{ mem.name }}</option></select>
            </div>
            <div class="form-group full-width">
              <label class="form-label">备注</label>
              <input v-model="note" placeholder="添加备注（可选）" class="form-input" />
            </div>
          </div>
          <button class="btn-primary" @click="submitRecord"><span>✓</span> 记一笔</button>
        </div>

        <!-- List -->
        <div v-if="activeTab === 'list'" class="tab-content">
          <div class="list-header">
            <h2 class="content-title" style="margin:0">☰ 账单</h2>
            <div class="filter-summary" v-if="records.length > 0">
              <span class="summary-item">收入 <strong class="income">+{{ fmt(filteredSummaries.income) }}</strong></span>
              <span class="summary-divider">|</span>
              <span class="summary-item">支出 <strong class="expense">-{{ fmt(filteredSummaries.expense) }}</strong></span>
              <span class="summary-divider">|</span>
              <span class="summary-item">净收支 <strong :class="filteredSummaries.net >= 0 ? 'income' : 'expense'">{{ fmt(filteredSummaries.net) }}</strong></span>
              <span class="summary-count">{{ records.length }} 笔</span>
            </div>
          </div>
          <div class="filter-bar">
            <select v-model="filterPeriod" @change="fetchFilteredRecords" class="filter-select">
              <option value="this_month">本月</option><option value="last_30">近30天</option><option value="all">全部</option>
            </select>
            <select v-model="filterType" @change="fetchFilteredRecords" class="filter-select">
              <option value="">全部类型</option><option value="income">收入</option><option value="expense">支出</option><option value="transfer">转账</option>
            </select>
            <select v-model="filterAccount" @change="fetchFilteredRecords" class="filter-select">
              <option value="">全部账户</option><option v-for="acc in accounts" :key="acc.id" :value="acc.id">{{ acc.name }}</option>
            </select>
            <select v-model="filterCategory" @change="fetchFilteredRecords" class="filter-select">
              <option value="">全部分类</option><option v-for="cat in categories" :key="cat.id" :value="cat.id">{{ cat.icon }} {{ cat.name }}</option>
            </select>
          </div>
          <div v-if="records.length === 0" class="empty-state"><div class="empty-icon">📋</div><div class="empty-text">暂无记录</div></div>
          <div v-for="record in records" :key="record.id" class="bill-item">
            <div class="bill-left">
              <div class="bill-icon-wrap" :class="record.type"><span>{{ record.type === 'expense' ? '↓' : record.type === 'income' ? '↑' : '↔' }}</span></div>
              <div class="bill-info">
                <div class="bill-category">{{ getCategoryInfo(record.category_id).icon || '' }} {{ getCategoryInfo(record.category_id).name || '未分类' }}</div>
                <div class="bill-meta"><span>{{ record.date }}</span><span class="dot">·</span><span>{{ getAccountName(record.account_id) }}</span></div>
              </div>
            </div>
            <div class="bill-mid" v-if="record.note"><span class="bill-note">{{ record.note }}</span></div>
            <div class="bill-amount" :class="record.type">{{ record.type === 'expense' ? '-' : '+' }}{{ fmt(record.amount) }}</div>
          </div>
        </div>

        <!-- Stats -->
        <div v-if="activeTab === 'stats'" class="tab-content">
          <h2 class="content-title">▤ 数据分析</h2>
          <div class="stats-grid">
            <div class="stats-chart-card glass"><h3 class="stats-subtitle">支出分类排行</h3><div style="height:280px"><div v-if="expenseByCategory.length===0" class="chart-empty">暂无支出数据</div><Bar v-else :data="barChartData" :options="barChartOptions" /></div></div>
            <div class="stats-chart-card glass"><h3 class="stats-subtitle">收支比例</h3><div style="height:280px;display:flex;align-items:center;justify-content:center"><div v-if="!stats.this_month_income&&!stats.this_month_expense" class="chart-empty">暂无数据</div><div v-else style="width:200px;height:200px"><Doughnut :data="doughnutData" :options="doughnutOptions" /></div></div></div>
          </div>
        </div>

        <!-- Manage -->
        <div v-if="activeTab === 'manage'" class="tab-content">
          <h2 class="content-title">⚙ 系统管理</h2>
          <div class="manage-tabs"><button v-for="t in [{id:'category',label:'分类管理'},{id:'account',label:'账户管理'}]" :key="t.id" class="manage-tab" :class="{ active: manageTab === t.id }" @click="manageTab = t.id">{{ t.label }}</button></div>

          <div v-if="manageTab === 'category'" class="manage-section">
            <div class="add-form"><div class="add-row"><input v-model="newCatName" placeholder="名称" class="form-input small" /><select v-model="newCatType" class="form-input small"><option value="expense">支出</option><option value="income">收入</option></select><input v-model="newCatIcon" placeholder="图标" class="form-input icon-input" /><input v-model="newCatColor" type="color" class="color-input" /><button class="btn-add" @click="addCategory">+ 添加</button></div></div>
            <div class="card-grid">
              <div v-for="cat in categories" :key="cat.id" class="manage-card">
                <div class="manage-card-icon" :style="{ background: cat.color + '18' }">{{ cat.icon }}</div>
                <div class="manage-card-body"><div class="manage-card-name">{{ cat.name }}</div><div class="manage-card-type" :class="cat.type">{{ cat.type === 'expense' ? '支出' : '收入' }}</div></div>
                <button class="btn-delete" @click="deleteCategory(cat.id)">✕</button>
              </div>
            </div>
          </div>

          <div v-if="manageTab === 'account'" class="manage-section">
            <div class="add-form"><div class="add-row"><input v-model="newAccName" placeholder="账户名称" class="form-input small" /><select v-model="newAccType" class="form-input small"><option value="cash">现金</option><option value="bank">银行卡</option><option value="wechat">微信</option><option value="alipay">支付宝</option><option value="credit">信用卡</option></select><button class="btn-add" @click="addAccount">+ 添加</button></div></div>
            <div class="card-grid">
              <div v-for="acc in accounts" :key="acc.id" class="manage-card">
                <div class="manage-card-icon">{{ acc.type === 'cash' ? '💵' : acc.type === 'bank' ? '🏦' : acc.type === 'wechat' ? '💬' : acc.type === 'alipay' ? '🔵' : '💳' }}</div>
                <div class="manage-card-body"><div class="manage-card-name">{{ acc.name }}</div><div class="manage-card-balance">{{ fmt(acc.balance) }}</div></div>
                <button class="btn-delete" @click="deleteAccount(acc.id)">✕</button>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>

    <!-- Toast -->
    <Transition name="toast"><div v-if="showToast" class="toast" :class="toastType">{{ toastMessage }}</div></Transition>
  </div>
</template>

<style scoped>
.app-layout { display: flex; min-height: 100vh; background: #0d0d1a; }

/* ===== Color Tokens ===== */
:root {
  --primary: #165dff;
  --primary-bg: rgba(22,93,255,0.12);
  --income: #00b42a;
  --income-bg: rgba(0,180,42,0.10);
  --expense: #f53f3f;
  --expense-bg: rgba(245,63,63,0.10);
  --neutral: #86909c;
  --neutral-bg: rgba(134,144,156,0.10);
  --text-primary: #f1f5f9;
  --text-secondary: #c0c5cc;
  --text-muted: #6b7280;
  --bg-card: rgba(255,255,255,0.035);
  --bg-card-hover: rgba(255,255,255,0.06);
  --bg-input: rgba(255,255,255,0.05);
  --border: rgba(255,255,255,0.06);
  --sidebar-bg: #0a0a16;
  --radius: 12px;
  --radius-sm: 8px;
}

/* ===== Sidebar ===== */
.sidebar { width: 220px; min-width: 220px; background: var(--sidebar-bg); border-right: 1px solid var(--border); display: flex; flex-direction: column; position: sticky; top: 0; height: 100vh; overflow: hidden; z-index: 100; transition: width .25s, min-width .25s; }
.sidebar.collapsed { width: 60px; min-width: 60px; }
.sidebar-header { display: flex; align-items: center; justify-content: space-between; padding: 20px 16px; border-bottom: 1px solid var(--border); }
.logo { display: flex; align-items: center; gap: 10px; }
.logo-icon { font-size: 22px; color: var(--primary); }
.logo-text { font-size: 17px; font-weight: 700; color: var(--text-primary); letter-spacing: .5px; }
.collapse-btn { background: none; border: 1px solid var(--border); color: var(--text-muted); width: 26px; height: 26px; border-radius: 6px; cursor: pointer; display: flex; align-items: center; justify-content: center; font-size: 10px; transition: all .2s; }
.collapse-btn:hover { background: var(--bg-card); color: var(--text-primary); }
.nav-list { flex: 1; display: flex; flex-direction: column; padding: 12px 8px; gap: 2px; }
.nav-item { display: flex; align-items: center; gap: 12px; padding: 10px 12px; background: transparent; border: none; border-radius: var(--radius-sm); color: var(--text-secondary); cursor: pointer; font-size: 14px; position: relative; transition: all .2s; text-align: left; width: 100%; }
.nav-item:hover { background: var(--bg-card); color: var(--text-primary); }
.nav-item.active { background: var(--primary-bg); color: var(--primary); }
.nav-icon { font-size: 15px; width: 20px; text-align: center; flex-shrink: 0; }
.nav-label { font-weight: 500; }
.nav-indicator { position: absolute; right: 8px; width: 4px; height: 4px; border-radius: 50%; background: var(--primary); }
.sidebar-footer { padding: 16px; border-top: 1px solid var(--border); }
.footer-date { font-size: 11px; color: var(--text-muted); }
.footer-version { font-size: 10px; color: var(--text-muted); margin-top: 4px; }

/* ===== Main ===== */
.main-area { flex: 1; padding: 24px 28px; overflow-y: auto; max-height: 100vh; background: #0d0d1a; }

/* ===== Stats ===== */
.stats-row { display: grid; grid-template-columns: repeat(4,1fr); gap: 16px; margin-bottom: 20px; }
.stat-card { display: flex; align-items: flex-start; gap: 14px; padding: 20px 24px; border-radius: var(--radius); }
.stat-icon-wrap { width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 18px; font-weight: 700; flex-shrink: 0; }
.stat-icon-wrap.income { background: var(--income-bg); color: var(--income); }
.stat-icon-wrap.expense { background: var(--expense-bg); color: var(--expense); }
.stat-icon-wrap.net { background: var(--primary-bg); color: var(--primary); }
.stat-icon-wrap.assets { background: rgba(255,255,255,0.06); color: var(--text-secondary); }
.stat-body { flex: 1; }
.stat-label { font-size: 12px; color: var(--text-muted); letter-spacing: .3px; margin-bottom: 4px; }
.stat-value { font-size: 24px; font-weight: 800; letter-spacing: -.5px; line-height: 1.2; }
.stat-value.income { color: var(--income); }
.stat-value.expense { color: var(--expense); }
.stat-value.net { color: var(--text-primary); }
.stat-value.assets { color: var(--text-primary); }
.stat-change { font-size: 11px; margin-top: 6px; font-weight: 600; }
.stat-change.up { color: var(--income); }
.stat-change.down { color: var(--expense); }
.stat-sub { font-size: 11px; color: var(--text-muted); margin-top: 6px; }

/* ===== Glass ===== */
.glass { background: var(--bg-card); backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px); border: 1px solid var(--border); }

/* ===== Charts ===== */
.charts-row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px; }
.chart-card { border-radius: var(--radius); padding: 20px 24px; display: flex; flex-direction: column; }
.chart-card.wide { grid-column: 1 / -1; }
.chart-header { margin-bottom: 16px; }
.chart-header h3 { font-size: 14px; font-weight: 600; color: var(--text-primary); margin: 0; }
.chart-body { flex: 1; height: 200px; position: relative; }
.chart-body.doughnut-wrap { display: flex; align-items: center; justify-content: center; }
.chart-empty { display: flex; align-items: center; justify-content: center; height: 100%; color: var(--text-muted); font-size: 13px; }

/* ===== Content ===== */
.content-area { border-radius: var(--radius); padding: 24px; }
.content-title { font-size: 18px; font-weight: 600; color: var(--text-primary); margin: 0 0 20px; display: flex; align-items: center; gap: 8px; }

/* ===== Form ===== */
.type-selector { display: flex; gap: 8px; margin-bottom: 20px; }
.type-btn { flex: 1; padding: 10px 16px; border: 1px solid var(--border); border-radius: var(--radius-sm); background: transparent; color: var(--text-secondary); cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 6px; font-size: 14px; transition: all .2s; }
.type-btn:hover { background: var(--bg-card); color: var(--text-primary); }
.type-btn.active { background: var(--primary); border-color: var(--primary); color: #fff; }
.type-icon { font-size: 14px; }

.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.form-group { display: flex; flex-direction: column; gap: 6px; }
.form-group.full-width { grid-column: 1 / -1; }
.form-label { font-size: 12px; font-weight: 600; color: var(--text-muted); letter-spacing: .3px; }
.input-wrap { position: relative; }
.input-prefix { position: absolute; left: 12px; top: 50%; transform: translateY(-50%); color: var(--text-muted); font-size: 14px; z-index: 1; pointer-events: none; }
.form-input { width: 100%; padding: 9px 12px; background: var(--bg-input); border: 1px solid var(--border); border-radius: var(--radius-sm); color: var(--text-primary); font-size: 14px; transition: border-color .2s, box-shadow .2s; box-sizing: border-box; appearance: none; }
.form-input.with-prefix { padding-left: 32px; }
.form-input:focus { border-color: var(--primary); box-shadow: 0 0 0 2px var(--primary-bg); }
.form-input::placeholder { color: var(--text-muted); }
.form-input.small { padding: 7px 10px; font-size: 13px; }
.form-input.icon-input { width: 56px; text-align: center; }
select.form-input { cursor: pointer; background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%236b7280' d='M6 8L1 3h10z'/%3E%3C/svg%3E"); background-repeat: no-repeat; background-position: right 10px center; padding-right: 32px; }
select.form-input option { background: #161623; color: #f1f5f9; }

.quick-amounts { display: flex; gap: 6px; margin-top: 6px; flex-wrap: wrap; }
.quick-btn { padding: 4px 12px; border: 1px solid var(--border); border-radius: 6px; background: var(--bg-card); color: var(--text-muted); cursor: pointer; font-size: 12px; transition: all .2s; }
.quick-btn:hover { border-color: var(--primary); color: var(--primary); background: var(--primary-bg); }

/* ===== Buttons ===== */
.btn-primary { width: 100%; margin-top: 20px; padding: 12px; background: var(--primary); border: none; border-radius: var(--radius-sm); color: #fff; font-size: 15px; font-weight: 600; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 8px; transition: all .2s; letter-spacing: .3px; }
.btn-primary:hover { background: #3b7bff; }
.btn-primary:active { transform: scale(.98); }
.btn-add { padding: 7px 16px; background: var(--primary); border: none; border-radius: var(--radius-sm); color: #fff; font-size: 13px; font-weight: 600; cursor: pointer; transition: all .2s; white-space: nowrap; }
.btn-add:hover { background: #3b7bff; }
.btn-delete { background: var(--expense-bg); border: none; color: var(--expense); width: 28px; height: 28px; border-radius: 6px; cursor: pointer; display: flex; align-items: center; justify-content: center; font-size: 12px; transition: all .2s; opacity: 0; flex-shrink: 0; }
.manage-card:hover .btn-delete { opacity: 1; }
.btn-delete:hover { background: rgba(245,63,63,0.2); }

/* ===== Bill List ===== */
.list-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; flex-wrap: wrap; gap: 8px; }
.filter-summary { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--text-muted); }
.summary-item strong { font-weight: 700; }
.summary-item strong.income { color: var(--income); }
.summary-item strong.expense { color: var(--expense); }
.summary-divider { color: var(--border); }
.summary-count { font-size: 11px; color: var(--text-muted); padding: 2px 8px; background: var(--bg-card); border-radius: 10px; }

.filter-bar { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }
.filter-select { padding: 7px 28px 7px 10px; background: var(--bg-input); border: 1px solid var(--border); border-radius: var(--radius-sm); color: var(--text-secondary); font-size: 12px; cursor: pointer; appearance: none; background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10' viewBox='0 0 10 10'%3E%3Cpath fill='%236b7280' d='M5 7L1 3h8z'/%3E%3C/svg%3E"); background-repeat: no-repeat; background-position: right 8px center; }
.filter-select:focus { border-color: var(--primary); }
.filter-select option { background: #161623; color: #f1f5f9; }

.bill-item { display: flex; align-items: center; gap: 12px; padding: 14px 16px; border-bottom: 1px solid var(--border); transition: background .15s; }
.bill-item:last-child { border-bottom: none; }
.bill-item:hover { background: var(--bg-card-hover); }
.bill-left { display: flex; align-items: center; gap: 12px; flex: 1; min-width: 0; }
.bill-icon-wrap { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 15px; font-weight: 700; flex-shrink: 0; }
.bill-icon-wrap.expense { background: var(--expense-bg); color: var(--expense); }
.bill-icon-wrap.income { background: var(--income-bg); color: var(--income); }
.bill-icon-wrap.transfer { background: var(--primary-bg); color: var(--primary); }
.bill-info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.bill-category { font-size: 14px; font-weight: 600; color: var(--text-primary); }
.bill-meta { font-size: 12px; color: var(--text-muted); display: flex; align-items: center; gap: 4px; }
.dot { color: var(--border); }
.bill-mid { flex: 0 1 auto; min-width: 0; max-width: 180px; }
.bill-note { font-size: 12px; color: var(--text-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bill-amount { font-size: 15px; font-weight: 700; white-space: nowrap; flex-shrink: 0; }
.bill-amount.expense { color: var(--expense); }
.bill-amount.income { color: var(--income); }

/* ===== Empty ===== */
.empty-state { text-align: center; padding: 48px 0; }
.empty-icon { font-size: 32px; margin-bottom: 10px; opacity: .25; }
.empty-text { color: var(--text-muted); font-size: 14px; }

/* ===== Stats Tab ===== */
.stats-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.stats-chart-card { border-radius: var(--radius); padding: 20px 24px; }
.stats-subtitle { font-size: 14px; font-weight: 600; color: var(--text-primary); margin: 0 0 14px; }

/* ===== Manage ===== */
.manage-tabs { display: flex; gap: 4px; margin-bottom: 18px; background: var(--bg-input); padding: 4px; border-radius: var(--radius-sm); width: fit-content; }
.manage-tab { padding: 7px 18px; border: none; border-radius: 6px; background: transparent; color: var(--text-secondary); cursor: pointer; font-size: 13px; font-weight: 500; transition: all .2s; }
.manage-tab.active { background: var(--bg-card); color: var(--text-primary); }
.manage-section { animation: fadeIn .2s ease; }
.add-form { margin-bottom: 16px; }
.add-row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.color-input { width: 36px; height: 36px; padding: 2px; border: 1px solid var(--border); border-radius: var(--radius-sm); background: transparent; cursor: pointer; }
.card-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 10px; }
.manage-card { display: flex; align-items: center; gap: 12px; padding: 14px 16px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--bg-card); transition: all .2s; }
.manage-card:hover { background: var(--bg-card-hover); }
.manage-card-icon { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 18px; flex-shrink: 0; }
.manage-card-body { flex: 1; min-width: 0; }
.manage-card-name { font-size: 14px; font-weight: 600; color: var(--text-primary); }
.manage-card-type { font-size: 11px; padding: 1px 8px; border-radius: 8px; display: inline-block; margin-top: 3px; font-weight: 500; }
.manage-card-type.expense { background: var(--expense-bg); color: var(--expense); }
.manage-card-type.income { background: var(--income-bg); color: var(--income); }
.manage-card-balance { font-size: 12px; color: var(--text-muted); font-weight: 600; margin-top: 2px; }

/* ===== Toast ===== */
.toast { position: fixed; bottom: 32px; left: 50%; transform: translateX(-50%); backdrop-filter: blur(12px); border: 1px solid var(--border); color: var(--text-primary); padding: 12px 28px; border-radius: var(--radius-sm); font-size: 14px; font-weight: 500; z-index: 1000; box-shadow: 0 8px 32px rgba(0,0,0,.4); }
.toast.success { background: rgba(0,180,42,0.15); }
.toast.error { background: rgba(245,63,63,0.15); }
.toast-enter-active { transition: all .3s ease; }
.toast-leave-active { transition: all .2s ease; }
.toast-enter-from { opacity: 0; transform: translateX(-50%) translateY(20px); }
.toast-leave-to { opacity: 0; transform: translateX(-50%) translateY(10px); }

@keyframes fadeIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }
.tab-content { animation: fadeIn .25s ease; }

/* ===== Responsive ===== */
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

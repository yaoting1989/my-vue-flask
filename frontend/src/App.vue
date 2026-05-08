<script setup>
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { Bar, Doughnut } from 'vue-chartjs'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js'

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
)

ChartJS.defaults.color = '#94a3b8'
ChartJS.defaults.borderColor = 'rgba(255,255,255,0.08)'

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
const newCatColor = ref('#2563eb')
const newAccName = ref('')
const newAccType = ref('cash')
const showToast = ref(false)
const toastMessage = ref('')
const sidebarCollapsed = ref(false)
const trendData = ref([])

const API = '/api'

const navItems = [
  { id: 'dashboard', icon: '◉', label: '总览' },
  { id: 'record', icon: '✎', label: '记账' },
  { id: 'list', icon: '☰', label: '账单' },
  { id: 'stats', icon: '▤', label: '统计' },
  { id: 'manage', icon: '⚙', label: '管理' }
]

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
    computeTrend()
  } catch (e) {
    console.error('获取数据失败', e)
  }
}

const computeTrend = () => {
  const daily = {}
  records.value.forEach(r => {
    if (r.type === 'expense') {
      daily[r.date] = (daily[r.date] || 0) + r.amount
    }
  })
  const sorted = Object.entries(daily).sort((a, b) => a[0].localeCompare(b[0]))
  trendData.value = sorted.slice(-14)
}

const expenseByCategory = computed(() => {
  const map = {}
  records.value.filter(r => r.type === 'expense').forEach(r => {
    const cat = categories.value.find(c => c.id === r.category_id)
    const name = cat ? `${cat.icon || ''} ${cat.name}` : '未分类'
    map[name] = (map[name] || 0) + r.amount
  })
  return Object.entries(map).sort((a, b) => b[1] - a[1]).slice(0, 8)
})

const barChartData = computed(() => ({
  labels: expenseByCategory.value.map(e => e[0]),
  datasets: [{
    label: '支出',
    data: expenseByCategory.value.map(e => e[1]),
    backgroundColor: [
      'rgba(37, 99, 235, 0.8)',
      'rgba(16, 185, 129, 0.8)',
      'rgba(239, 68, 68, 0.8)',
      'rgba(245, 158, 11, 0.8)',
      'rgba(139, 92, 246, 0.8)',
      'rgba(236, 72, 153, 0.8)',
      'rgba(6, 182, 212, 0.8)',
      'rgba(168, 85, 247, 0.8)'
    ],
    borderRadius: 4,
    borderSkipped: false
  }]
}))

const barChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  indexAxis: 'y',
  plugins: {
    legend: { display: false },
    tooltip: {
      backgroundColor: 'rgba(15, 15, 26, 0.9)',
      titleColor: '#f1f5f9',
      bodyColor: '#94a3b8',
      borderColor: 'rgba(255,255,255,0.1)',
      borderWidth: 1,
      callbacks: {
        label: ctx => ` ¥${ctx.raw.toFixed(2)}`
      }
    }
  },
  scales: {
    x: {
      grid: { color: 'rgba(255,255,255,0.04)' },
      ticks: {
        color: '#64748b',
        callback: v => '¥' + v.toFixed(0)
      }
    },
    y: {
      grid: { display: false },
      ticks: {
        color: '#94a3b8',
        font: { size: 12 }
      }
    }
  }
}

const doughnutData = computed(() => {
  const totalIncome = stats.value.total_income || 0
  const totalExpense = stats.value.total_expense || 0
  return {
    labels: ['收入', '支出'],
    datasets: [{
      data: [totalIncome, totalExpense],
      backgroundColor: ['rgba(16, 185, 129, 0.8)', 'rgba(239, 68, 68, 0.8)'],
      borderColor: ['rgba(16, 185, 129, 0.4)', 'rgba(239, 68, 68, 0.4)'],
      borderWidth: 2,
      hoverOffset: 8
    }]
  }
})

const doughnutOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'bottom',
      labels: {
        color: '#94a3b8',
        padding: 16,
        usePointStyle: true,
        font: { size: 12 }
      }
    },
    tooltip: {
      backgroundColor: 'rgba(15, 15, 26, 0.9)',
      titleColor: '#f1f5f9',
      bodyColor: '#94a3b8',
      borderColor: 'rgba(255,255,255,0.1)',
      borderWidth: 1,
      callbacks: {
        label: ctx => ` ${ctx.label}: ¥${ctx.raw.toFixed(2)}`
      }
    }
  },
  cutout: '65%'
}

const trendChartData = computed(() => ({
  labels: trendData.value.map(e => e[0].slice(5)),
  datasets: [{
    label: '支出趋势',
    data: trendData.value.map(e => e[1]),
    borderColor: '#2563eb',
    backgroundColor: 'rgba(37, 99, 235, 0.08)',
    fill: true,
    tension: 0.4,
    pointRadius: 3,
    pointBackgroundColor: '#2563eb',
    pointBorderColor: '#1a1a2e',
    pointBorderWidth: 2,
    borderWidth: 2
  }]
}))

const trendChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: false },
    tooltip: {
      backgroundColor: 'rgba(15, 15, 26, 0.9)',
      titleColor: '#f1f5f9',
      bodyColor: '#94a3b8',
      borderColor: 'rgba(255,255,255,0.1)',
      borderWidth: 1,
      callbacks: {
        label: ctx => ` ¥${ctx.raw.toFixed(2)}`
      }
    }
  },
  scales: {
    x: {
      grid: { display: false },
      ticks: { color: '#64748b', font: { size: 11 } }
    },
    y: {
      grid: { color: 'rgba(255,255,255,0.04)' },
      ticks: {
        color: '#64748b',
        callback: v => '¥' + v
      }
    }
  }
}

const filteredCategories = computed(() => {
  if (recordType.value === 'transfer') return []
  return categories.value.filter(c => c.type === recordType.value)
})

const submitRecord = async () => {
  if (!amount.value || !selectedCategory.value || !selectedAccount.value) {
    showToastMessage('请填写完整信息')
    return
  }

  const body = {
    type: recordType.value,
    amount: parseFloat(amount.value),
    date: selectedDate.value,
    category_id: selectedCategory.value,
    account_id: selectedAccount.value,
    to_account_id: recordType.value === 'transfer' ? toAccount.value : null,
    member_id: selectedMember.value || 1,
    note: note.value
  }

  try {
    const res = await fetch(`${API}/transactions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    })
    if (res.ok) {
      amount.value = ''
      note.value = ''
      selectedCategory.value = ''
      toAccount.value = ''
      showToastMessage('记账成功！')
      fetchData()
    }
  } catch (e) {
    showToastMessage('记账失败：' + e.message)
  }
}

const addCategory = async () => {
  if (!newCatName.value) return
  try {
    await fetch(`${API}/categories`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: newCatName.value,
        type: newCatType.value,
        icon: newCatIcon.value,
        color: newCatColor.value
      })
    })
    newCatName.value = ''
    showToastMessage('分类添加成功')
    fetchData()
  } catch (e) {
    showToastMessage('添加失败：' + e.message)
  }
}

const deleteCategory = async (id) => {
  if (!confirm('确定删除此分类吗？')) return
  try {
    await fetch(`${API}/categories?id=${id}`, { method: 'DELETE' })
    showToastMessage('分类已删除')
    fetchData()
  } catch (e) {
    showToastMessage('删除失败：' + e.message)
  }
}

const addAccount = async () => {
  if (!newAccName.value) return
  try {
    await fetch(`${API}/accounts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: newAccName.value, type: newAccType.value, balance: 0 })
    })
    newAccName.value = ''
    showToastMessage('账户添加成功')
    fetchData()
  } catch (e) {
    showToastMessage('添加失败：' + e.message)
  }
}

const deleteAccount = async (id) => {
  if (!confirm('确定删除此账户吗？')) return
  try {
    await fetch(`${API}/accounts?id=${id}`, { method: 'DELETE' })
    showToastMessage('账户已删除')
    fetchData()
  } catch (e) {
    showToastMessage('删除失败：' + e.message)
  }
}

const showToastMessage = (msg) => {
  toastMessage.value = msg
  showToast.value = true
  setTimeout(() => { showToast.value = false }, 2500)
}

const getCategoryInfo = (id) => {
  const cat = categories.value.find(c => c.id === id)
  return cat || {}
}

const getAccountName = (id) => {
  const acc = accounts.value.find(a => a.id === id)
  return acc ? acc.name : ''
}

const getMemberName = (id) => {
  const mem = members.value.find(m => m.id === id)
  return mem ? mem.name : ''
}

const formatAmount = (v) => {
  return '¥' + (v || 0).toFixed(2)
}

onMounted(() => {
  fetchData()
})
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
        <button
          v-for="item in navItems"
          :key="item.id"
          class="nav-item"
          :class="{ active: activeTab === item.id }"
          @click="activeTab = item.id"
        >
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
      <!-- Top Stats Cards -->
      <section class="stats-row">
        <div class="stat-card glass income">
          <div class="stat-icon">↑</div>
          <div class="stat-info">
            <div class="stat-label">总收入</div>
            <div class="stat-value">{{ formatAmount(stats.total_income) }}</div>
          </div>
          <div class="stat-trend">+{{ ((stats.total_income || 0) / (stats.total_expense || 1) * 100).toFixed(0) }}%</div>
        </div>
        <div class="stat-card glass expense">
          <div class="stat-icon">↓</div>
          <div class="stat-info">
            <div class="stat-label">总支出</div>
            <div class="stat-value">{{ formatAmount(stats.total_expense) }}</div>
          </div>
        </div>
        <div class="stat-card glass net">
          <div class="stat-icon">◆</div>
          <div class="stat-info">
            <div class="stat-label">净收入</div>
            <div class="stat-value">{{ formatAmount(stats.net_income) }}</div>
          </div>
        </div>
        <div class="stat-card glass assets">
          <div class="stat-icon">●</div>
          <div class="stat-info">
            <div class="stat-label">总资产</div>
            <div class="stat-value">{{ formatAmount(stats.total_assets) }}</div>
          </div>
        </div>
      </section>

      <!-- Charts Row (only on dashboard) -->
      <section v-if="activeTab === 'dashboard'" class="charts-row">
        <div class="chart-card glass">
          <div class="chart-header">
            <h3>支出分类</h3>
            <span class="chart-badge">本月</span>
          </div>
          <div class="chart-body">
            <div v-if="expenseByCategory.length === 0" class="chart-empty">暂无支出数据</div>
            <Bar v-else :data="barChartData" :options="barChartOptions" />
          </div>
        </div>
        <div class="chart-card glass">
          <div class="chart-header">
            <h3>收支概况</h3>
            <span class="chart-badge">累计</span>
          </div>
          <div class="chart-body doughnut-wrap">
            <div v-if="!stats.total_income && !stats.total_expense" class="chart-empty">暂无数据</div>
            <Doughnut v-else :data="doughnutData" :options="doughnutOptions" />
          </div>
        </div>
        <div class="chart-card glass wide">
          <div class="chart-header">
            <h3>支出趋势</h3>
            <span class="chart-badge">近14天</span>
          </div>
          <div class="chart-body">
            <div v-if="trendData.length === 0" class="chart-empty">暂无趋势数据</div>
            <div v-else style="height: 100%; width: 100%; position: relative">
              <canvas ref="trendCanvas" style="display:none"></canvas>
              <div style="height: 100%">
                <Bar
                  v-if="trendData.length > 0"
                  :data="trendChartData"
                  :options="trendChartOptions"
                  style="height: 100%"
                />
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Tab Content -->
      <section class="content-area glass">
        <!-- Record -->
        <div v-if="activeTab === 'record'" class="tab-content">
          <h2 class="content-title">✎ 记一笔</h2>
          <div class="type-selector">
            <button
              v-for="t in [{id:'expense',label:'支出',icon:'↓'},{id:'income',label:'收入',icon:'↑'},{id:'transfer',label:'转账',icon:'↔'}]"
              :key="t.id"
              class="type-btn"
              :class="{ active: recordType === t.id }"
              @click="recordType = t.id"
            >
              <span class="type-icon">{{ t.icon }}</span>
              <span>{{ t.label }}</span>
            </button>
          </div>

          <div class="form-grid">
            <div class="form-group">
              <label class="form-label">
                <span class="label-icon">¥</span>
                金额
              </label>
              <div class="input-wrap">
                <span class="input-prefix">¥</span>
                <input v-model="amount" type="number" step="0.01" placeholder="0.00" class="form-input with-prefix" />
              </div>
            </div>
            <div class="form-group">
              <label class="form-label">
                <span class="label-icon">📅</span>
                日期
              </label>
              <div class="input-wrap">
                <span class="input-prefix">📅</span>
                <input v-model="selectedDate" type="date" class="form-input with-prefix" />
              </div>
            </div>

            <div v-if="recordType !== 'transfer'" class="form-group">
              <label class="form-label">
                <span class="label-icon">📂</span>
                分类
              </label>
              <select v-model="selectedCategory" class="form-input">
                <option value="" disabled>选择分类</option>
                <option v-for="cat in filteredCategories" :key="cat.id" :value="cat.id">
                  {{ cat.icon }} {{ cat.name }}
                </option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label">
                <span class="label-icon">🏦</span>
                {{ recordType === 'transfer' ? '转出账户' : '账户' }}
              </label>
              <select v-model="selectedAccount" class="form-input">
                <option value="" disabled>选择账户</option>
                <option v-for="acc in accounts" :key="acc.id" :value="acc.id">
                  {{ acc.name }} ({{ formatAmount(acc.balance) }})
                </option>
              </select>
            </div>

            <div v-if="recordType === 'transfer'" class="form-group">
              <label class="form-label">
                <span class="label-icon">🏦</span>
                转入账户
              </label>
              <select v-model="toAccount" class="form-input">
                <option value="" disabled>选择账户</option>
                <option v-for="acc in accounts.filter(a => a.id != selectedAccount)" :key="acc.id" :value="acc.id">
                  {{ acc.name }}
                </option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label">
                <span class="label-icon">👤</span>
                成员
              </label>
              <select v-model="selectedMember" class="form-input">
                <option value="">选择成员</option>
                <option v-for="mem in members" :key="mem.id" :value="mem.id">{{ mem.name }}</option>
              </select>
            </div>

            <div class="form-group full-width">
              <label class="form-label">
                <span class="label-icon">📝</span>
                备注
              </label>
              <input v-model="note" placeholder="添加备注（可选）" class="form-input" />
            </div>
          </div>

          <button class="btn-primary" @click="submitRecord">
            <span>✓</span>
            记一笔
          </button>
        </div>

        <!-- List -->
        <div v-if="activeTab === 'list'" class="tab-content">
          <h2 class="content-title">☰ 账单记录</h2>
          <div v-if="records.length === 0" class="empty-state">
            <div class="empty-icon">📋</div>
            <div class="empty-text">暂无记录，去记一笔吧</div>
          </div>
          <div v-for="record in records" :key="record.id" class="bill-item" :class="record.type">
            <div class="bill-left">
              <div class="bill-icon-wrap" :class="record.type">
                <span>{{ record.type === 'expense' ? '↓' : record.type === 'income' ? '↑' : '↔' }}</span>
              </div>
              <div class="bill-info">
                <div class="bill-category">{{ getCategoryInfo(record.category_id).icon || '' }} {{ getCategoryInfo(record.category_id).name || '未分类' }}</div>
                <div class="bill-meta">
                  <span>{{ record.date }}</span>
                  <span class="dot">·</span>
                  <span>{{ getAccountName(record.account_id) }}</span>
                  <span v-if="record.note" class="dot">·</span>
                  <span v-if="record.note" class="bill-note">{{ record.note }}</span>
                </div>
              </div>
            </div>
            <div class="bill-amount" :class="record.type">
              {{ record.type === 'expense' ? '-' : '+' }}{{ formatAmount(record.amount) }}
            </div>
          </div>
        </div>

        <!-- Stats -->
        <div v-if="activeTab === 'stats'" class="tab-content">
          <h2 class="content-title">▤ 数据分析</h2>
          <div class="stats-grid">
            <div class="stats-chart-card glass">
              <h3 class="stats-subtitle">支出分类排行</h3>
              <div style="height: 280px">
                <div v-if="expenseByCategory.length === 0" class="chart-empty">暂无支出数据</div>
                <Bar v-else :data="barChartData" :options="barChartOptions" />
              </div>
            </div>
            <div class="stats-chart-card glass">
              <h3 class="stats-subtitle">收支比例</h3>
              <div style="height: 280px; display: flex; align-items: center; justify-content: center">
                <div v-if="!stats.total_income && !stats.total_expense" class="chart-empty">暂无数据</div>
                <div v-else style="width: 220px; height: 220px">
                  <Doughnut :data="doughnutData" :options="doughnutOptions" />
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Manage -->
        <div v-if="activeTab === 'manage'" class="tab-content">
          <h2 class="content-title">⚙ 系统管理</h2>
          <div class="manage-tabs">
            <button
              v-for="t in [{id:'category',label:'分类'},{id:'account',label:'账户'}]"
              :key="t.id"
              class="manage-tab"
              :class="{ active: manageTab === t.id }"
              @click="manageTab = t.id"
            >{{ t.label }}</button>
          </div>

          <!-- Category Management -->
          <div v-if="manageTab === 'category'" class="manage-section">
            <div class="add-form">
              <div class="add-row">
                <input v-model="newCatName" placeholder="名称" class="form-input small" />
                <select v-model="newCatType" class="form-input small">
                  <option value="expense">支出</option>
                  <option value="income">收入</option>
                </select>
                <input v-model="newCatIcon" placeholder="图标" class="form-input icon-input" />
                <input v-model="newCatColor" type="color" class="color-input" />
                <button class="btn-add" @click="addCategory">+ 添加</button>
              </div>
            </div>
            <div class="list-items">
              <div v-for="cat in categories" :key="cat.id" class="list-item">
                <div class="item-info">
                  <span class="item-icon" :style="{ background: cat.color + '22' }">{{ cat.icon }}</span>
                  <span>{{ cat.name }}</span>
                  <span class="item-type-badge" :class="cat.type">{{ cat.type === 'expense' ? '支出' : '收入' }}</span>
                </div>
                <button class="btn-delete" @click="deleteCategory(cat.id)">✕</button>
              </div>
            </div>
          </div>

          <!-- Account Management -->
          <div v-if="manageTab === 'account'" class="manage-section">
            <div class="add-form">
              <div class="add-row">
                <input v-model="newAccName" placeholder="账户名称" class="form-input small" />
                <select v-model="newAccType" class="form-input small">
                  <option value="cash">现金</option>
                  <option value="bank">银行卡</option>
                  <option value="wechat">微信</option>
                  <option value="alipay">支付宝</option>
                  <option value="credit">信用卡</option>
                </select>
                <button class="btn-add" @click="addAccount">+ 添加</button>
              </div>
            </div>
            <div class="list-items">
              <div v-for="acc in accounts" :key="acc.id" class="list-item">
                <div class="item-info">
                  <span class="item-icon">{{ acc.type === 'cash' ? '💵' : acc.type === 'bank' ? '🏦' : acc.type === 'wechat' ? '💬' : acc.type === 'alipay' ? '🔵' : '💳' }}</span>
                  <span>{{ acc.name }}</span>
                  <span class="item-balance">{{ formatAmount(acc.balance) }}</span>
                </div>
                <button class="btn-delete" @click="deleteAccount(acc.id)">✕</button>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>

    <!-- Toast -->
    <Transition name="toast">
      <div v-if="showToast" class="toast">{{ toastMessage }}</div>
    </Transition>
  </div>
</template>

<style scoped>
.app-layout {
  display: flex;
  min-height: 100vh;
  background: var(--bg-primary);
}

/* ===== Sidebar ===== */
.sidebar {
  width: var(--sidebar-width);
  min-width: var(--sidebar-width);
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  padding: 0;
  transition: width 0.25s ease, min-width 0.25s ease;
  position: sticky;
  top: 0;
  height: 100vh;
  overflow: hidden;
  z-index: 100;
}

.sidebar.collapsed {
  width: 60px;
  min-width: 60px;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 16px;
  border-bottom: 1px solid var(--border-color);
}

.logo {
  display: flex;
  align-items: center;
  gap: 10px;
}

.logo-icon {
  font-size: 24px;
  color: var(--accent);
}

.logo-text {
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: 1px;
}

.collapse-btn {
  background: none;
  border: 1px solid var(--border-color);
  color: var(--text-muted);
  width: 26px;
  height: 26px;
  border-radius: 6px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  transition: all 0.2s;
}

.collapse-btn:hover {
  background: var(--bg-card);
  color: var(--text-primary);
}

.nav-list {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 12px 8px;
  gap: 2px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 14px;
  position: relative;
  transition: all 0.2s;
  text-align: left;
  width: 100%;
}

.nav-item:hover {
  background: var(--bg-card);
  color: var(--text-primary);
}

.nav-item.active {
  background: rgba(37, 99, 235, 0.12);
  color: var(--accent);
}

.nav-icon {
  font-size: 16px;
  width: 20px;
  text-align: center;
  flex-shrink: 0;
}

.nav-label {
  font-weight: 500;
}

.nav-indicator {
  position: absolute;
  right: 8px;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--accent);
}

.sidebar-footer {
  padding: 16px;
  border-top: 1px solid var(--border-color);
}

.footer-date {
  font-size: 11px;
  color: var(--text-muted);
}

.footer-version {
  font-size: 10px;
  color: var(--text-muted);
  margin-top: 4px;
}

/* ===== Main Area ===== */
.main-area {
  flex: 1;
  padding: 24px 28px;
  overflow-y: auto;
  max-height: 100vh;
  background: var(--bg-primary);
}

/* ===== Stats Cards ===== */
.stats-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
  border-radius: var(--radius);
  position: relative;
  overflow: hidden;
}

.stat-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
}

.stat-card.income::before { background: var(--green); }
.stat-card.expense::before { background: var(--red); }
.stat-card.net::before { background: var(--accent); }
.stat-card.assets::before { background: var(--amber); }

.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  font-weight: 700;
  flex-shrink: 0;
}

.stat-card.income .stat-icon { background: var(--green-bg); color: var(--green); }
.stat-card.expense .stat-icon { background: var(--red-bg); color: var(--red); }
.stat-card.net .stat-icon { background: var(--blue-bg); color: var(--accent); }
.stat-card.assets .stat-icon { background: var(--amber-bg); color: var(--amber); }

.stat-info {
  flex: 1;
}

.stat-label {
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 4px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.5px;
}

.stat-trend {
  font-size: 12px;
  font-weight: 600;
  color: var(--green);
  padding: 2px 8px;
  background: var(--green-bg);
  border-radius: 20px;
  white-space: nowrap;
}

/* ===== Glass ===== */
.glass {
  background: var(--bg-card);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--border-color);
  box-shadow: var(--shadow);
}

/* ===== Charts ===== */
.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 20px;
}

.chart-card {
  border-radius: var(--radius);
  padding: 18px;
  display: flex;
  flex-direction: column;
}

.chart-card.wide {
  grid-column: 1 / -1;
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
}

.chart-header h3 {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
}

.chart-badge {
  font-size: 11px;
  color: var(--text-muted);
  padding: 2px 10px;
  border-radius: 12px;
  background: var(--bg-card-hover);
  border: 1px solid var(--border-color);
}

.chart-body {
  flex: 1;
  height: 200px;
  position: relative;
}

.chart-body.doughnut-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
}

.chart-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--text-muted);
  font-size: 13px;
}

/* ===== Content Area ===== */
.content-area {
  border-radius: var(--radius);
  padding: 24px;
}

.content-title {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
  margin: 0 0 20px;
  display: flex;
  align-items: center;
  gap: 8px;
}

/* ===== Form ===== */
.type-selector {
  display: flex;
  gap: 8px;
  margin-bottom: 20px;
}

.type-btn {
  flex: 1;
  padding: 10px 16px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  font-size: 14px;
  transition: all 0.2s;
}

.type-btn:hover {
  background: var(--bg-card);
  color: var(--text-primary);
}

.type-btn.active {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}

.type-icon {
  font-size: 14px;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-group.full-width {
  grid-column: 1 / -1;
}

.form-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 6px;
  text-transform: uppercase;
  letter-spacing: 0.3px;
}

.label-icon {
  font-size: 12px;
}

.input-wrap {
  position: relative;
}

.input-prefix {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-muted);
  font-size: 13px;
  z-index: 1;
  pointer-events: none;
}

.form-input {
  width: 100%;
  padding: 9px 12px;
  background: var(--bg-input);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  font-size: 14px;
  transition: border-color 0.2s, box-shadow 0.2s;
  box-sizing: border-box;
  appearance: none;
  -webkit-appearance: none;
}

.form-input.with-prefix {
  padding-left: 32px;
}

.form-input:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-glow);
}

.form-input::placeholder {
  color: var(--text-muted);
}

.form-input.small {
  padding: 7px 10px;
  font-size: 13px;
}

.form-input.icon-input {
  width: 56px;
  text-align: center;
}

select.form-input {
  cursor: pointer;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%2364748b' d='M6 8L1 3h10z'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 10px center;
  padding-right: 32px;
}

select.form-input option {
  background: #1a1a2e;
  color: #f1f5f9;
}

/* ===== Buttons ===== */
.btn-primary {
  width: 100%;
  margin-top: 20px;
  padding: 12px;
  background: var(--accent);
  border: none;
  border-radius: var(--radius-sm);
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: all 0.2s;
  letter-spacing: 0.5px;
}

.btn-primary:hover {
  background: var(--accent-hover);
  box-shadow: 0 0 24px var(--accent-glow);
}

.btn-primary:active {
  transform: scale(0.98);
}

.btn-add {
  padding: 7px 16px;
  background: var(--accent);
  border: none;
  border-radius: var(--radius-sm);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.btn-add:hover {
  background: var(--accent-hover);
}

.btn-delete {
  background: var(--red-bg);
  border: none;
  color: var(--red);
  width: 28px;
  height: 28px;
  border-radius: 6px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  transition: all 0.2s;
  opacity: 0;
}

.list-item:hover .btn-delete {
  opacity: 1;
}

.btn-delete:hover {
  background: rgba(239, 68, 68, 0.2);
}

/* ===== Bill List ===== */
.bill-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-color);
  transition: background 0.2s;
}

.bill-item:last-child {
  border-bottom: none;
}

.bill-item:hover {
  background: var(--bg-card-hover);
}

.bill-left {
  display: flex;
  align-items: center;
  gap: 14px;
}

.bill-icon-wrap {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 700;
  flex-shrink: 0;
}

.bill-icon-wrap.expense {
  background: var(--red-bg);
  color: var(--red);
}

.bill-icon-wrap.income {
  background: var(--green-bg);
  color: var(--green);
}

.bill-icon-wrap.transfer {
  background: var(--blue-bg);
  color: var(--accent);
}

.bill-info {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.bill-category {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.bill-meta {
  font-size: 12px;
  color: var(--text-muted);
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}

.dot {
  color: var(--border-color);
}

.bill-note {
  color: var(--text-muted);
  max-width: 160px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.bill-amount {
  font-size: 16px;
  font-weight: 700;
  white-space: nowrap;
}

.bill-amount.expense {
  color: var(--red);
}

.bill-amount.income {
  color: var(--green);
}

/* ===== Empty State ===== */
.empty-state {
  text-align: center;
  padding: 48px 0;
}

.empty-icon {
  font-size: 36px;
  margin-bottom: 12px;
  opacity: 0.3;
}

.empty-text {
  color: var(--text-muted);
  font-size: 14px;
}

/* ===== Stats Tab ===== */
.stats-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.stats-chart-card {
  border-radius: var(--radius);
  padding: 18px;
}

.stats-subtitle {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 14px;
}

/* ===== Manage ===== */
.manage-tabs {
  display: flex;
  gap: 6px;
  margin-bottom: 18px;
  background: var(--bg-input);
  padding: 4px;
  border-radius: var(--radius-sm);
  width: fit-content;
}

.manage-tab {
  padding: 7px 18px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.2s;
}

.manage-tab.active {
  background: var(--bg-card);
  color: var(--text-primary);
}

.manage-section {
  animation: fadeIn 0.2s ease;
}

.add-form {
  margin-bottom: 16px;
}

.add-row {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.color-input {
  width: 36px;
  height: 36px;
  padding: 2px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  background: transparent;
  cursor: pointer;
}

.list-items {
  display: flex;
  flex-direction: column;
}

.list-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-color);
  transition: background 0.2s;
}

.list-item:last-child {
  border-bottom: none;
}

.list-item:hover {
  background: var(--bg-card-hover);
}

.item-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.item-icon {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
}

.item-type-badge {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 500;
}

.item-type-badge.expense {
  background: var(--red-bg);
  color: var(--red);
}

.item-type-badge.income {
  background: var(--green-bg);
  color: var(--green);
}

.item-balance {
  font-size: 12px;
  color: var(--text-muted);
  font-weight: 600;
}

/* ===== Toast ===== */
.toast {
  position: fixed;
  bottom: 32px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(15, 15, 26, 0.95);
  backdrop-filter: blur(12px);
  border: 1px solid var(--border-color);
  color: var(--text-primary);
  padding: 12px 28px;
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 500;
  z-index: 1000;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
}

.toast-enter-active {
  transition: all 0.3s ease;
}

.toast-leave-active {
  transition: all 0.2s ease;
}

.toast-enter-from {
  opacity: 0;
  transform: translateX(-50%) translateY(20px);
}

.toast-leave-to {
  opacity: 0;
  transform: translateX(-50%) translateY(10px);
}

/* ===== Animations ===== */
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.tab-content {
  animation: fadeIn 0.25s ease;
}

/* ===== Responsive ===== */
@media (max-width: 768px) {
  .sidebar {
    width: 60px;
    min-width: 60px;
  }
  .sidebar .logo-text,
  .sidebar .nav-label,
  .sidebar .nav-indicator,
  .sidebar .sidebar-footer {
    display: none;
  }
  .sidebar .collapse-btn {
    display: none;
  }
  .sidebar .sidebar-header {
    justify-content: center;
    padding: 16px 8px;
  }
  .sidebar .nav-item {
    justify-content: center;
    padding: 10px 8px;
  }
  .main-area {
    padding: 16px;
  }
  .stats-row {
    grid-template-columns: repeat(2, 1fr);
  }
  .charts-row {
    grid-template-columns: 1fr;
  }
  .chart-card.wide {
    grid-column: 1;
  }
  .form-grid {
    grid-template-columns: 1fr;
  }
  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>

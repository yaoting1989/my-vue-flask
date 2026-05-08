<script setup>
import { ref, onMounted } from 'vue'

const activeTab = ref('record')
const manageTab = ref('category')
const recordType = ref('expense')
const amount = ref('')
const selectedDate = ref(new Date().toISOString().split('T')[0])
const selectedCategory = ref('')
const selectedAccount = ref('')
const selectedMember = ref('')
const note = ref('')
const records = ref([])
const categories = ref([])
const accounts = ref([])
const members = ref([])
const stats = ref({})

// 新分类
const newCatName = ref('')
const newCatType = ref('expense')
const newCatIcon = ref('📌')
const newCatColor = ref('#999999')

// 新账户
const newAccName = ref('')
const newAccType = ref('cash')

const API = 'http://localhost:5000/api'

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
    console.error('获取数据失败', e)
  }
}

const submitRecord = async () => {
  if (!amount.value || !selectedCategory.value || !selectedAccount.value) {
    alert('请填写完整信息')
    return
  }
  
  try {
    const res = await fetch(`${API}/transactions`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        type: recordType.value,
        amount: parseFloat(amount.value),
        date: selectedDate.value,
        category_id: selectedCategory.value,
        account_id: selectedAccount.value,
        member_id: selectedMember.value || 1,
        note: note.value
      })
    })
    
    if (res.ok) {
      amount.value = ''
      note.value = ''
      fetchData()
      alert('记账成功！')
    }
  } catch (e) {
    alert('记账失败：' + e.message)
  }
}

const addCategory = async () => {
  if (!newCatName.value) return
  try {
    await fetch(`${API}/categories`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        name: newCatName.value,
        type: newCatType.value,
        icon: newCatIcon.value,
        color: newCatColor.value
      })
    })
    newCatName.value = ''
    fetchData()
  } catch (e) {
    alert('添加失败：' + e.message)
  }
}

const deleteCategory = async (id) => {
  if (!confirm('确定删除此分类吗？')) return
  try {
    await fetch(`${API}/categories?id=${id}`, { method: 'DELETE' })
    fetchData()
  } catch (e) {
    alert('删除失败：' + e.message)
  }
}

const addAccount = async () => {
  if (!newAccName.value) return
  try {
    await fetch(`${API}/accounts`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        name: newAccName.value,
        type: newAccType.value,
        balance: 0
      })
    })
    newAccName.value = ''
    fetchData()
  } catch (e) {
    alert('添加失败：' + e.message)
  }
}

const deleteAccount = async (id) => {
  if (!confirm('确定删除此账户吗？')) return
  try {
    await fetch(`${API}/accounts?id=${id}`, { method: 'DELETE' })
    fetchData()
  } catch (e) {
    alert('删除失败：' + e.message)
  }
}

const getCategoryName = (id) => {
  const cat = categories.value.find(c => c.id === id)
  return cat ? `${cat.icon || ''} ${cat.name}` : ''
}

const getAccountName = (id) => {
  const acc = accounts.value.find(a => a.id === id)
  return acc ? acc.name : ''
}

const getMemberName = (id) => {
  const mem = members.value.find(m => m.id === id)
  return mem ? mem.name : ''
}

const tabStyle = (tab) => ({
  padding: '10px 20px',
  border: 'none',
  background: activeTab.value === tab ? '#3498db' : 'transparent',
  color: activeTab.value === tab ? 'white' : '#666',
  cursor: 'pointer',
  borderRadius: '5px 5px 0 0'
})

const typeBtnStyle = (type) => {
  const colors = { expense: '#e74c3c', income: '#2ecc71', transfer: '#3498db' }
  return {
    flex: 1,
    padding: '10px',
    border: `2px solid ${colors[type]}`,
    background: recordType.value === type ? colors[type] : 'white',
    color: recordType.value === type ? 'white' : colors[type],
    cursor: 'pointer',
    borderRadius: '5px'
  }
}

const tabStyle2 = (tab) => ({
  padding: '8px 16px',
  border: 'none',
  background: manageTab.value === tab ? '#95a5a6' : 'transparent',
  color: manageTab.value === tab ? 'white' : '#666',
  cursor: 'pointer',
  borderRadius: '4px'
})
</script>

<template>
  <div style="max-width: 800px; margin: 0 auto; padding: 20px; font-family: 'Microsoft YaHei', Arial, sans-serif">
    <h1 style="text-align: center; color: #2c3e50">🏠 家庭收支管理系统</h1>
    
    <!-- 统计概览 -->
    <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 20px">
      <div style="background: #e8f5e9; padding: 15px; border-radius: 8px; text-align: center">
        <div style="font-size: 12px; color: #666">总收入</div>
        <div style="font-size: 20px; color: #2ecc71; font-weight: bold">¥{{ stats.total_income?.toFixed(2) || '0.00' }}</div>
      </div>
      <div style="background: #ffebee; padding: 15px; border-radius: 8px; text-align: center">
        <div style="font-size: 12px; color: #666">总支出</div>
        <div style="font-size: 20px; color: #e74c3c; font-weight: bold">¥{{ stats.total_expense?.toFixed(2) || '0.00' }}</div>
      </div>
      <div style="background: #e3f2fd; padding: 15px; border-radius: 8px; text-align: center">
        <div style="font-size: 12px; color: #666">净收入</div>
        <div style="font-size: 20px; color: #3498db; font-weight: bold">¥{{ stats.net_income?.toFixed(2) || '0.00' }}</div>
      </div>
      <div style="background: #fff3e0; padding: 15px; border-radius: 8px; text-align: center">
        <div style="font-size: 12px; color: #666">总资产</div>
        <div style="font-size: 20px; color: #f39c12; font-weight: bold">¥{{ stats.total_assets?.toFixed(2) || '0.00' }}</div>
      </div>
    </div>

    <!-- 标签切换 -->
    <div style="display: flex; gap: 10px; margin-bottom: 20px; border-bottom: 2px solid #eee">
      <button @click="activeTab = 'record'" :style="tabStyle('record')">📝 记账</button>
      <button @click="activeTab = 'list'" :style="tabStyle('list')">📋 账单</button>
      <button @click="activeTab = 'stats'" :style="tabStyle('stats')">📊 统计</button>
      <button @click="activeTab = 'manage'" :style="tabStyle('manage')">⚙️ 管理</button>
    </div>

    <!-- 记账表单 -->
    <div v-if="activeTab === 'record'" style="background: #f8f9fa; padding: 20px; border-radius: 8px">
      <div style="display: flex; gap: 10px; margin-bottom: 15px">
        <button @click="recordType = 'expense'" :style="typeBtnStyle('expense')">💸 支出</button>
        <button @click="recordType = 'income'" :style="typeBtnStyle('income')">💰 收入</button>
        <button @click="recordType = 'transfer'" :style="typeBtnStyle('transfer')">🔄 转账</button>
      </div>

      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px">
        <div>
          <label>金额 *</label>
          <input v-model="amount" type="number" placeholder="0.00" style="width: 100%; padding: 8px; margin-top: 5px">
        </div>
        <div>
          <label>日期</label>
          <input v-model="selectedDate" type="date" style="width: 100%; padding: 8px; margin-top: 5px">
        </div>
        <div>
          <label>分类 *</label>
          <select v-model="selectedCategory" style="width: 100%; padding: 8px; margin-top: 5px">
            <option value="">请选择</option>
            <option v-for="cat in categories.filter(c => c.type === recordType || (recordType === 'expense' && c.type === 'expense') || (recordType === 'income' && c.type === 'income'))"
                    :value="cat.id" :key="cat.id">
              {{ cat.icon }} {{ cat.name }}
            </option>
          </select>
        </div>
        <div>
          <label>账户 *</label>
          <select v-model="selectedAccount" style="width: 100%; padding: 8px; margin-top: 5px">
            <option value="">请选择</option>
            <option v-for="acc in accounts" :value="acc.id" :key="acc.id">{{ acc.name }} (¥{{ acc.balance?.toFixed(2) }})</option>
          </select>
        </div>
        <div>
          <label>成员</label>
          <select v-model="selectedMember" style="width: 100%; padding: 8px; margin-top: 5px">
            <option value="">请选择</option>
            <option v-for="mem in members" :value="mem.id" :key="mem.id">{{ mem.name }}</option>
          </select>
        </div>
        <div>
          <label>备注</label>
          <input v-model="note" placeholder="可选" style="width: 100%; padding: 8px; margin-top: 5px">
        </div>
      </div>

      <button @click="submitRecord" style="width: 100%; padding: 12px; margin-top: 20px; background: #3498db; color: white; border: none; border-radius: 5px; font-size: 16px; cursor: pointer">
        ✅ 记一笔
      </button>
    </div>

    <!-- 账单列表 -->
    <div v-if="activeTab === 'list'">
      <div v-for="record in records" :key="record.id" style="background: white; border: 1px solid #eee; padding: 15px; margin-bottom: 10px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center">
        <div>
          <div style="font-size: 18px; font-weight: bold">
            {{ record.type === 'expense' ? '💸' : record.type === 'income' ? '💰' : '🔄' }}
            {{ getCategoryName(record.category_id) }}
          </div>
          <div style="font-size: 12px; color: #999; margin-top: 5px">
            {{ record.date }} | {{ getAccountName(record.account_id) }} | {{ getMemberName(record.member_id) }}
          </div>
          <div v-if="record.note" style="font-size: 12px; color: #666; margin-top: 3px">📝 {{ record.note }}</div>
        </div>
        <div :style="{fontSize: '20px', fontWeight: 'bold', color: record.type === 'expense' ? '#e74c3c' : '#2ecc71'}">
          {{ record.type === 'expense' ? '-' : '+' }}¥{{ record.amount?.toFixed(2) }}
        </div>
      </div>
      <div v-if="records.length === 0" style="text-align: center; padding: 40px; color: #999">暂无记录，快去记账吧！</div>
    </div>

    <!-- 统计页面 -->
    <div v-if="activeTab === 'stats'">
      <h3>支出分类统计</h3>
      <div v-for="cat in stats.category_stats || []" :key="cat.name" style="background: white; padding: 10px; margin-bottom: 8px; border-radius: 5px; display: flex; justify-content: space-between">
        <span>{{ cat.icon }} {{ cat.name }}</span>
        <span style="color: #e74c3c; font-weight: bold">¥{{ cat.total?.toFixed(2) }}</span>
      </div>
    </div>

    <!-- 管理页面 -->
    <div v-if="activeTab === 'manage'">
      <div style="display: flex; gap: 10px; margin-bottom: 15px">
        <button @click="manageTab = 'category'" :style="tabStyle2('category')">分类管理</button>
        <button @click="manageTab = 'account'" :style="tabStyle2('account')">账户管理</button>
        <button @click="manageTab = 'member'" :style="tabStyle2('member')">成员管理</button>
      </div>

      <!-- 分类管理 -->
      <div v-if="manageTab === 'category'">
        <h3>添加新分类</h3>
        <div style="display: grid; grid-template-columns: 1fr 1fr auto auto auto; gap: 10px; margin-bottom: 15px">
          <input v-model="newCatName" placeholder="分类名称" style="padding: 8px">
          <select v-model="newCatType" style="padding: 8px">
            <option value="expense">支出</option>
            <option value="income">收入</option>
          </select>
          <input v-model="newCatIcon" placeholder="图标" style="width: 60px; padding: 8px">
          <input v-model="newCatColor" type="color" style="width: 40px; padding: 4px">
          <button @click="addCategory" style="padding: 8px 16px; background: #2ecc71; color: white; border: none; border-radius: 4px; cursor: pointer">添加</button>
        </div>
        <div v-for="cat in categories" :key="cat.id" style="background: white; padding: 10px; margin-bottom: 8px; border-radius: 5px; display: flex; justify-content: space-between; align-items: center">
          <span>{{ cat.icon }} {{ cat.name }} ({{ cat.type === 'expense' ? '支出' : '收入' }})</span>
          <button @click="deleteCategory(cat.id)" style="background: #e74c3c; color: white; border: none; padding: 5px 10px; border-radius: 4px; cursor: pointer">删除</button>
        </div>
      </div>

      <!-- 账户管理 -->
      <div v-if="manageTab === 'account'">
        <h3>添加新账户</h3>
        <div style="display: grid; grid-template-columns: 1fr 1fr auto; gap: 10px; margin-bottom: 15px">
          <input v-model="newAccName" placeholder="账户名称" style="padding: 8px">
          <select v-model="newAccType" style="padding: 8px">
            <option value="cash">现金</option>
            <option value="bank">银行卡</option>
            <option value="wechat">微信</option>
            <option value="alipay">支付宝</option>
            <option value="credit">信用卡</option>
          </select>
          <button @click="addAccount" style="padding: 8px 16px; background: #3498db; color: white; border: none; border-radius: 4px; cursor: pointer">添加</button>
        </div>
        <div v-for="acc in accounts" :key="acc.id" style="background: white; padding: 10px; margin-bottom: 8px; border-radius: 5px; display: flex; justify-content: space-between; align-items: center">
          <span>{{ acc.name }} (余额: ¥{{ acc.balance?.toFixed(2) }})</span>
          <button @click="deleteAccount(acc.id)" style="background: #e74c3c; color: white; border: none; padding: 5px 10px; border-radius: 4px; cursor: pointer">删除</button>
        </div>
      </div>
    </div>
  </div>
</template>

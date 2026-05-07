<script setup>
import { ref, onMounted } from 'vue'

const message = ref('')
const table = ref([])
const loading = ref(false)

const fetchData = async () => {
  loading.value = true
  try {
    const res = await fetch('http://localhost:5000/')
    const data = await res.json()
    message.value = data.message
  } catch (e) {
    message.value = '无法连接后端，请先启动后端服务'
  }
  loading.value = false
}

const fetchTable = async () => {
  loading.value = true
  try {
    const res = await fetch('http://localhost:5000/api/multiply/9')
    const data = await res.json()
    table.value = data.table
  } catch (e) {
    table.value = ['后端未启动']
  }
  loading.value = false
}

onMounted(() => {
  fetchData()
  fetchTable()
})
</script>

<template>
  <div style="padding: 20px; font-family: Arial">
    <h1>Vue + Flask 项目</h1>
    <p>{{ message }}</p>
    <h2>九九乘法表</h2>
    <div v-if="loading">加载中...</div>
    <div v-else style="display: flex; flex-wrap: wrap; gap: 10px">
      <span v-for="item in table" :key="item" style="padding: 5px 10px; background: #f0f0f0; border-radius: 4px">
        {{ item }}
      </span>
    </div>
  </div>
</template>

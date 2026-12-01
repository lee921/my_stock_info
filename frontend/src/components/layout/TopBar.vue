<template>
  <header class="topbar">
    <div class="brand">
      <div class="brand-mark">📈</div>
      <span>板块与概念资金流动监控系统</span>
    </div>
    <nav class="topnav">
      <RouterLink v-for="item in nav" :key="item.path" :to="item.path">
        <span>{{ item.icon }}</span>{{ item.label }}
      </RouterLink>
    </nav>
    <div class="topbar-right">
      <span>{{ dateText }} {{ timeText }}</span>
      <span><i class="live-dot"></i>{{ marketOpen ? '交易中' : '休市' }}</span>
    </div>
  </header>
</template>

<script setup>
import { computed } from 'vue'
import { useClock } from '../../composables/useClock'

const { now } = useClock()

const nav = [
  { path: '/overview', label: '市场总览', icon: '🏠' },
  { path: '/rankings', label: '板块排行', icon: '📊' },
  { path: '/sectors', label: '板块详情', icon: '🔍' },
  { path: '/relation', label: '关联分析', icon: '🔗' }
]

const pad = (n) => String(n).padStart(2, '0')
const dateText = computed(() => {
  const d = now.value
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
})
const timeText = computed(() => {
  const d = now.value
  return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
})
// 与后端一致的交易时段判断（周末 + 9:15-11:35 / 12:55-15:05）
const marketOpen = computed(() => {
  const d = now.value
  if (d.getDay() === 0 || d.getDay() === 6) return false
  const m = d.getHours() * 60 + d.getMinutes()
  return (m >= 555 && m <= 695) || (m >= 775 && m <= 905)
})
</script>

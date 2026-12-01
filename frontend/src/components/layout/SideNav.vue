<template>
  <aside class="sidebar">
    <RouterLink v-for="item in items" :key="item.path" :to="item.path">
      <span>{{ item.icon }}</span>{{ item.label }}
    </RouterLink>
    <div class="side-foot">
      数据来源：东方财富公开接口<br />
      资金分类为成交特征统计<br />
      不构成投资建议
    </div>
  </aside>
</template>

<script setup>
const items = [
  { path: '/overview', label: '市场总览', icon: '🏠' },
  { path: '/rankings', label: '板块排行', icon: '📊' },
  { path: '/sectors', label: '板块详情', icon: '🧭' },
  { path: '/relation', label: '关联分析', icon: '🔗' }
]
</script>

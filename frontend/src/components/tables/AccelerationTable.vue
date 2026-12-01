<template>
  <table class="table">
    <thead>
      <tr>
        <th style="width: 52px">排名</th>
        <th class="left">板块名称</th>
        <th>窗口增量</th>
        <th>每分钟速度</th>
        <th>状态</th>
      </tr>
    </thead>
    <tbody>
      <tr v-if="!rows.length">
        <td colspan="5"><div class="empty">{{ emptyText }}</div></td>
      </tr>
      <tr v-for="row in rows" :key="row.sector_code" @click="$emit('select', row)">
        <td><span class="rank-badge">{{ row.rank }}</span></td>
        <td class="left">
          <span class="sector-name">{{ row.sector_name }}</span>
          <span class="sector-code">{{ row.sector_code }}</span>
        </td>
        <td :class="trendClass(row.window_delta)">{{ formatMoney(row.window_delta, { signed: true }) }}</td>
        <td :class="trendClass(row.speed_per_min)">{{ formatMoney(row.speed_per_min, { signed: true }) }}/分</td>
        <td><span :class="trendClass(row.window_delta)">{{ row.positive ? '流入' : '流出' }}</span></td>
      </tr>
    </tbody>
  </table>
</template>

<script setup>
import { formatMoney, trendClass } from '../../composables/useFormat'

defineProps({
  rows: { type: Array, default: () => [] },
  emptyText: { type: String, default: '暂无数据' }
})
defineEmits(['select'])
</script>

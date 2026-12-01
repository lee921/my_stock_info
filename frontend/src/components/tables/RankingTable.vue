<template>
  <table class="table">
    <thead>
      <tr>
        <th style="width: 52px">排名</th>
        <th class="left">{{ nameLabel }}</th>
        <th>涨跌幅</th>
        <th>主力净流入</th>
        <th>成交额</th>
        <th>流入占比</th>
      </tr>
    </thead>
    <tbody>
      <tr v-if="!rows.length">
        <td colspan="6" class="empty-cell">
          <div class="empty">{{ emptyText }}</div>
        </td>
      </tr>
      <tr v-for="row in rows" :key="row.sector_code" @click="$emit('select', row)">
        <td><span class="rank-badge" :class="rankClass(row.rank)">{{ row.rank }}</span></td>
        <td class="left">
          <span class="sector-name">{{ row.sector_name }}</span>
          <span class="sector-code">{{ row.sector_code }}</span>
        </td>
        <td :class="trendClass(row.change_pct)">{{ formatPct(row.change_pct) }}</td>
        <td :class="trendClass(row.main_net_inflow)">{{ formatMoney(row.main_net_inflow, { signed: true }) }}</td>
        <td>{{ formatMoney(row.amount) }}</td>
        <td :class="trendClass(row.main_net_ratio)">{{ formatPct(row.main_net_ratio) }}</td>
      </tr>
    </tbody>
  </table>
</template>

<script setup>
import { formatMoney, formatPct, trendClass } from '../../composables/useFormat'

defineProps({
  rows: { type: Array, default: () => [] },
  nameLabel: { type: String, default: '板块名称' },
  emptyText: { type: String, default: '暂无数据' }
})
defineEmits(['select'])

function rankClass(rank) {
  return { top1: rank === 1, top2: rank === 2, top3: rank === 3 }
}
</script>

<style scoped>
.empty-cell { padding: 0 !important; }
</style>

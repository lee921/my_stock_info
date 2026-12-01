<template>
  <div class="stat-tile">
    <div class="stat-label">{{ label }}</div>
    <div class="stat-value" :class="valueClass">{{ value }}</div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { trendClass } from '../../composables/useFormat'

const props = defineProps({
  label: String,
  value: [String, Number],
  trend: [Number, String]
})
const valueClass = computed(() => trendClass(props.trend))
</script>

<style scoped>
.stat-tile { padding: 10px 12px; border-radius: 8px; background: rgba(10, 16, 32, .55); border: 1px solid var(--border-soft); }
.stat-label { font-size: 12px; color: var(--text-3); }
.stat-value { margin-top: 6px; font-size: 20px; font-weight: 700; font-variant-numeric: tabular-nums; }
</style>

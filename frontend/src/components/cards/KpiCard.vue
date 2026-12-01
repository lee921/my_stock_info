<template>
  <div class="kpi" :class="accent">
    <div class="kpi-label"><span>{{ icon }}</span>{{ label }}</div>
    <div class="kpi-value" :class="valueClass">{{ value }}</div>
    <div class="kpi-sub">
      <span v-if="sub" :class="subClass">{{ sub }}</span>
      <span v-if="extra">{{ extra }}</span>
    </div>
    <Sparkline v-if="series && series.length > 1" class="kpi-spark" :data="series" :color="sparkColor" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import Sparkline from '../charts/Sparkline.vue'
import { UP_COLOR, DOWN_COLOR, trendClass } from '../../composables/useFormat'

const props = defineProps({
  label: String,
  value: [String, Number],
  sub: [String, Number],
  extra: String,
  icon: { type: String, default: '📌' },
  accent: { type: String, default: '' },
  trend: [Number, String],
  series: { type: Array, default: () => [] }
})

const valueClass = computed(() => trendClass(props.trend))
const subClass = computed(() => trendClass(props.trend))
// 走势线按序列自身首尾变化决定配色，避免与主数值趋势不一致
const sparkColor = computed(() => {
  const s = props.series
  if (!s || s.length < 2) return UP_COLOR
  return s[s.length - 1] - s[0] < 0 ? DOWN_COLOR : UP_COLOR
})
</script>

<template>
  <EChart :option="option" :height="height" />
</template>

<script setup>
// 资金趋势折线图：多条累计序列，深色网格、蓝色系。
import { computed } from 'vue'
import EChart from './EChart.vue'

const props = defineProps({
  series: { type: Array, default: () => [] },   // [{ name, points: [[x, y], ...], color }]
  height: { type: String, default: '260px' },
  yFormatter: { type: Function, default: (v) => v }
})

const option = computed(() => ({
  backgroundColor: 'transparent',
  grid: { left: 8, right: 16, top: 36, bottom: 8, containLabel: true },
  tooltip: {
    trigger: 'axis',
    backgroundColor: 'rgba(17,26,46,.95)',
    borderColor: '#1f2d47',
    textStyle: { color: '#e8eefc', fontSize: 12 },
    valueFormatter: (v) => props.yFormatter(v)
  },
  legend: {
    top: 0, right: 0, icon: 'circle', itemWidth: 8, itemHeight: 8,
    textStyle: { color: '#9aa8c2', fontSize: 12 }
  },
  xAxis: {
    type: 'category',
    data: props.series[0]?.points.map((p) => p[0]) || [],
    axisLine: { lineStyle: { color: '#1f2d47' } },
    axisLabel: { color: '#64748b', fontSize: 11 },
    splitLine: { show: false }
  },
  yAxis: {
    type: 'value',
    axisLabel: { color: '#64748b', fontSize: 11, formatter: (v) => props.yFormatter(v) },
    splitLine: { lineStyle: { color: 'rgba(31,45,71,.5)' } }
  },
  series: props.series.map((s) => ({
    name: s.name,
    type: 'line',
    showSymbol: false,
    smooth: true,
    lineStyle: { width: 2, color: s.color },
    itemStyle: { color: s.color },
    areaStyle: s.area
      ? {
          color: {
            type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: s.color + '55' },
              { offset: 1, color: s.color + '00' }
            ]
          }
        }
      : undefined,
    data: s.points.map((p) => p[1])
  }))
}))
</script>

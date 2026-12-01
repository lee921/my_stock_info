<template>
  <EChart :option="option" height="248px" />
</template>

<script setup>
// 环形图：用于板块资金分布（行业/概念、流入/流出）。
import { computed } from 'vue'
import EChart from './EChart.vue'

const props = defineProps({
  items: { type: Array, default: () => [] }, // [{ name, value, color }]
  centerLabel: { type: String, default: '' },
  centerValue: { type: String, default: '' }
})

const option = computed(() => ({
  backgroundColor: 'transparent',
  tooltip: {
    trigger: 'item',
    backgroundColor: 'rgba(17,26,46,.95)',
    borderColor: '#1f2d47',
    textStyle: { color: '#e8eefc', fontSize: 12 }
  },
  legend: {
    orient: 'vertical', right: 4, top: 'center', icon: 'circle',
    itemWidth: 9, itemHeight: 9, itemGap: 14,
    textStyle: { color: '#9aa8c2', fontSize: 12 }
  },
  series: [
    {
      type: 'pie',
      radius: ['58%', '80%'],
      center: ['36%', '50%'],
      avoidLabelOverlap: false,
      itemStyle: { borderColor: '#111a2e', borderWidth: 2 },
      label: {
        show: true,
        position: 'center',
        formatter: () => `{v|${props.centerValue}}\n{l|${props.centerLabel}}`,
        rich: {
          v: { color: '#e8eefc', fontSize: 20, fontWeight: 700, lineHeight: 30 },
          l: { color: '#64748b', fontSize: 12 }
        }
      },
      emphasis: { label: { show: true } },
      data: props.items.map((i) => ({
        name: i.name, value: i.value, itemStyle: { color: i.color }
      }))
    }
  ]
}))
</script>

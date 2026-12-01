<template>
  <svg :viewBox="`0 0 ${W} ${H}`" :preserveAspectRatio="`none`" class="spark">
    <defs>
      <linearGradient :id="gradId" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" :stop-color="color" stop-opacity="0.28" />
        <stop offset="100%" :stop-color="color" stop-opacity="0" />
      </linearGradient>
    </defs>
    <polygon :points="areaPoints" :fill="`url(#${gradId})`" />
    <polyline :points="linePoints" :stroke="color" fill="none" stroke-width="1.6"
      stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke" />
  </svg>
</template>

<script setup>
// 迷你走势图：输入按时间顺序的值序列，自动归一化到视口内。
// 输入顺序决定趋势方向（最后一个值在最右），调用方需保证时间升序。
import { computed } from 'vue'

const props = defineProps({
  data: { type: Array, default: () => [] },
  color: { type: String, default: '#ef4444' }
})

const W = 100
const H = 34
const PAD = 3

const gradId = `spark-${Math.random().toString(36).slice(2, 8)}`

function scaled() {
  const d = props.data
  if (d.length < 2) return []
  const min = Math.min(...d)
  const max = Math.max(...d)
  const span = max - min || 1
  return d.map((v, i) => {
    const x = PAD + (i / (d.length - 1)) * (W - PAD * 2)
    const y = H - PAD - ((v - min) / span) * (H - PAD * 2)
    return [x, y]
  })
}

const linePoints = computed(() =>
  scaled().map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(' ')
)
const areaPoints = computed(() => {
  const pts = scaled()
  if (!pts.length) return ''
  const first = pts[0][0].toFixed(2)
  const last = pts[pts.length - 1][0].toFixed(2)
  return `${first},${H} ${linePoints.value} ${last},${H}`
})
</script>

<style scoped>
.spark { display: block; overflow: hidden; }
</style>

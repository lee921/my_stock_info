<template>
  <div ref="host" class="chart"></div>
</template>

<script setup>
// ECharts 基础封装：统一响应式尺寸与深色主题参数。
import { onMounted, onUnmounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  option: { type: Object, required: true },
  height: { type: String, default: '260px' }
})

const host = ref(null)
let chart = null
let observer = null

function render() {
  if (!chart) return
  chart.setOption(props.option, true)
}

onMounted(() => {
  chart = echarts.init(host.value, null, { renderer: 'canvas' })
  host.value.style.height = props.height
  render()
  observer = new ResizeObserver(() => chart && chart.resize())
  observer.observe(host.value)
})

watch(() => props.option, render, { deep: true })

onUnmounted(() => {
  if (observer) observer.disconnect()
  if (chart) chart.dispose()
  chart = null
})
</script>

// 轮询组合式函数：页面隐藏或组件卸载时自动停止，避免后台空转请求。
import { onMounted, onUnmounted, ref } from 'vue'

export function usePolling(fetcher, intervalMs = 30000) {
  const loading = ref(false)
  const error = ref(null)
  let timer = null

  async function run() {
    if (document.hidden) return
    loading.value = true
    try {
      await fetcher()
      error.value = null
    } catch (e) {
      error.value = e.message || String(e)
    } finally {
      loading.value = false
    }
  }

  function start() {
    stop()
    timer = setInterval(run, intervalMs)
  }
  function stop() {
    if (timer) clearInterval(timer)
    timer = null
  }
  function onVisibility() {
    if (document.hidden) stop()
    else { run(); start() }
  }

  onMounted(() => { run(); start(); document.addEventListener('visibilitychange', onVisibility) })
  onUnmounted(() => { stop(); document.removeEventListener('visibilitychange', onVisibility) })

  return { loading, error, refresh: run }
}
